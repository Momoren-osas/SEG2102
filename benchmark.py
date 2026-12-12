import time
import random
import os
import numpy as np
import pandas as pd
import concurrent.futures
import mysql.connector
from pymongo import MongoClient
from config import MYSQL_CONFIG, MONGO_URI, MONGO_DB_NAME, RECORD_SCALES, CONCURRENCY_THREADS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

# Fixed seed for strict reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

CATEGORIES = ['Electronics', 'Home', 'Apparel', 'Automotive', 'Books']
NUM_RUNS = 3  # Repeated independent runs for mean ± std

def generate_record(idx):
    return {
        "order_id": idx,
        "customer_name": f"User_{idx}",
        "product_category": random.choice(CATEGORIES),
        "amount": round(random.uniform(5.0, 500.0), 2)
    }

def setup_environments(records):
    # 1. Setup MySQL Baseline
    conn = mysql.connector.connect(
        host=MYSQL_CONFIG['host'], user=MYSQL_CONFIG['user'],
        password=MYSQL_CONFIG['password'], port=MYSQL_CONFIG['port']
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_CONFIG['database']};")
    cursor.execute(f"USE {MYSQL_CONFIG['database']};")
    cursor.execute("DROP TABLE IF EXISTS orders;")
    cursor.execute("""
        CREATE TABLE orders (
            order_id INT PRIMARY KEY,
            customer_name VARCHAR(100),
            product_category VARCHAR(50),
            amount DECIMAL(10, 2),
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_category (product_category)
        ) ENGINE=InnoDB;
    """)
    query = "INSERT INTO orders (order_id, customer_name, product_category, amount) VALUES (%s, %s, %s, %s)"
    batch_size = 1000
    for i in range(0, len(records), batch_size):
        batch = [(r['order_id'], r['customer_name'], r['product_category'], r['amount']) for r in records[i:i+batch_size]]
        cursor.executemany(query, batch)
    conn.commit()
    cursor.close()
    conn.close()

    # 2. Setup MongoDB Collections (Baseline vs Ablation/Proposed)
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    
    # Collection A: Default Single-Index MongoDB
    db.orders_default.drop()
    db.orders_default.create_index([("product_category", 1)])
    
    # Collection B: Proposed Compound-Indexed MongoDB
    db.orders_proposed.drop()
    db.orders_proposed.create_index([("product_category", 1), ("amount", 1)])
    
    for i in range(0, len(records), batch_size):
        # Copy dicts so MongoDB _id mutation doesn't collide across collections
        batch_a = [dict(r) for r in records[i:i+batch_size]]
        batch_b = [dict(r) for r in records[i:i+batch_size]]
        db.orders_default.insert_many(batch_a)
        db.orders_proposed.insert_many(batch_b)
        
    # Capture Index & Storage Overhead (MB)
    stats_default = db.command("collStats", "orders_default")
    stats_proposed = db.command("collStats", "orders_proposed")
    
    index_mb_default = round(stats_default['totalIndexSize'] / (1024 * 1024), 3)
    index_mb_proposed = round(stats_proposed['totalIndexSize'] / (1024 * 1024), 3)
    client.close()
    
    return index_mb_default, index_mb_proposed

# --- Worker Functions Returning Per-Query Latencies (ms) ---
def worker_mysql(n_queries):
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor()
    query = "SELECT product_category, amount FROM orders WHERE product_category = %s AND amount > 100 LIMIT 50;"
    latencies = []
    for _ in range(n_queries):
        cat = random.choice(CATEGORIES)
        t0 = time.perf_counter()
        cursor.execute(query, (cat,))
        cursor.fetchall()
        latencies.append((time.perf_counter() - t0) * 1000)
    cursor.close()
    conn.close()
    return latencies

def worker_mongo_default(n_queries):
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    latencies = []
    for _ in range(n_queries):
        cat = random.choice(CATEGORIES)
        t0 = time.perf_counter()
        list(db.orders_default.find({"product_category": cat, "amount": {"$gt": 100}}).limit(50))
        latencies.append((time.perf_counter() - t0) * 1000)
    client.close()
    return latencies

def worker_mongo_ablation(n_queries):
    # Compound Index WITHOUT Covered Projection (still fetches full documents)
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    latencies = []
    for _ in range(n_queries):
        cat = random.choice(CATEGORIES)
        t0 = time.perf_counter()
        list(db.orders_proposed.find({"product_category": cat, "amount": {"$gt": 100}}).limit(50))
        latencies.append((time.perf_counter() - t0) * 1000)
    client.close()
    return latencies

def worker_mongo_proposed(n_queries):
    # Proposed: Compound Index WITH Covered Projection (zero disk document fetch)
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    latencies = []
    projection = {"_id": 0, "product_category": 1, "amount": 1}
    for _ in range(n_queries):
        cat = random.choice(CATEGORIES)
        t0 = time.perf_counter()
        list(db.orders_proposed.find({"product_category": cat, "amount": {"$gt": 100}}, projection).limit(50))
        latencies.append((time.perf_counter() - t0) * 1000)
    client.close()
    return latencies

def execute_workload(worker_fn, threads, total_queries):
    # Warm-up pass (10% of queries) to stabilize buffer pools
    worker_fn(max(10, total_queries // 10))
    
    run_means, run_p95s, run_thrus = [], [], []
    queries_per_thread = total_queries // threads
    
    for _ in range(NUM_RUNS):
        all_latencies = []
        t_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
            futures = [executor.submit(worker_fn, queries_per_thread) for _ in range(threads)]
            for f in concurrent.futures.as_completed(futures):
                all_latencies.extend(f.result())
        total_time = time.perf_counter() - t_start
        
        run_means.append(np.mean(all_latencies))
        run_p95s.append(np.percentile(all_latencies, 95))
        run_thrus.append(total_queries / total_time)
        
    return {
        "Mean_Latency_ms": round(np.mean(run_means), 3),
        "Std_Latency_ms": round(np.std(run_means), 3),
        "p95_Latency_ms": round(np.mean(run_p95s), 3),
        "Throughput_ops": round(np.mean(run_thrus), 1),
        "Std_Throughput_ops": round(np.std(run_thrus), 1)
    }

def run_benchmark():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    results = []
    TOTAL_QUERIES = 1000

    for scale in RECORD_SCALES:
        print(f"\n================ Scale: {scale} Records ================")
        records = [generate_record(i) for i in range(1, scale + 1)]
        idx_def_mb, idx_prop_mb = setup_environments(records)
        print(f"Index Overhead -> Default Mongo: {idx_def_mb} MB | Proposed Compound Mongo: {idx_prop_mb} MB")

        methods = [
            ("MySQL_Baseline", worker_mysql, "N/A"),
            ("Mongo_Default_Baseline", worker_mongo_default, idx_def_mb),
            ("Ablation_Compound_Only", worker_mongo_ablation, idx_prop_mb),
            ("Proposed_Covered_Compound", worker_mongo_proposed, idx_prop_mb)
        ]

        for threads in CONCURRENCY_THREADS:
            print(f"  Testing Concurrency: {threads} threads...")
            for method_name, fn, idx_size in methods:
                metrics = execute_workload(fn, threads, TOTAL_QUERIES)
                row = {
                    "Scale": scale,
                    "Threads": threads,
                    "Method": method_name,
                    "Index_Size_MB": idx_size,
                    **metrics
                }
                results.append(row)

    df = pd.DataFrame(results)
    csv_path = os.path.join(RESULTS_DIR, 'raw_benchmark_results.csv')
    df.to_csv(csv_path, index=False)
    print(f"\nCompleted! Saved detailed metrics to {csv_path}")

if __name__ == "__main__":
    run_benchmark()