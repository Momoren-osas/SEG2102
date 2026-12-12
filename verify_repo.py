import argparse
import os
import sys
import pandas as pd
from config import MYSQL_CONFIG, MONGO_URI, MONGO_DB_NAME, RECORD_SCALES, CONCURRENCY_THREADS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
EVIDENCE_DIR = os.path.join(BASE_DIR, "evidence")

REQUIRED_FILES = [
    "docker-compose.yml",
    "requirements.txt",
    "config.py",
    "setup_dbs.py",
    "benchmark.py",
    "plot_results.py",
    "README.md",
    ".gitignore",
]

EXPECTED_METHODS = {
    "MySQL_Baseline",
    "Mongo_Default_Baseline",
    "Ablation_Compound_Only",
    "Proposed_Covered_Compound",
}

EXPECTED_COLUMNS = [
    "Scale",
    "Threads",
    "Method",
    "Index_Size_MB",
    "Mean_Latency_ms",
    "Std_Latency_ms",
    "p95_Latency_ms",
    "Throughput_ops",
    "Std_Throughput_ops",
]

EXPECTED_EVIDENCE = [
    "01_docker_containers.png",
    "02_benchmark_terminal.png",
    "03_csv_raw_output.png",
    "04_generated_charts.png",
]


def verify_static():
    """Verify repository structure, CSV integrity, plot files, and evidence screenshots."""
    ok = True

    missing_files = [f for f in REQUIRED_FILES if not os.path.isfile(os.path.join(BASE_DIR, f))]
    if missing_files:
        print(f"[FAIL] Missing required files: {missing_files}")
        ok = False
    else:
        print(f"[PASS] All {len(REQUIRED_FILES)} required repository files present.")

    csv_path = os.path.join(RESULTS_DIR, "raw_benchmark_results.csv")
    if not os.path.isfile(csv_path):
        print(f"[FAIL] Missing {csv_path}")
        ok = False
    else:
        df = pd.read_csv(csv_path)
        expected_rows = len(RECORD_SCALES) * len(CONCURRENCY_THREADS) * len(EXPECTED_METHODS)
        if list(df.columns) != EXPECTED_COLUMNS:
            print(f"[FAIL] Unexpected CSV columns: {list(df.columns)}")
            ok = False
        elif len(df) != expected_rows:
            print(f"[FAIL] Expected {expected_rows} rows, found {len(df)}")
            ok = False
        elif set(df["Method"].unique()) != EXPECTED_METHODS:
            print(f"[FAIL] Unexpected Method values: {set(df['Method'].unique())}")
            ok = False
        else:
            numeric_cols = [
                "Scale",
                "Threads",
                "Mean_Latency_ms",
                "Std_Latency_ms",
                "p95_Latency_ms",
                "Throughput_ops",
                "Std_Throughput_ops",
            ]
            has_nan = df[numeric_cols].isna().any().any()
            if has_nan:
                print("[FAIL] NaN values found in numeric result columns.")
                ok = False
            else:
                print(f"[PASS] CSV validated ({len(df)} rows, all scales/threads/methods complete).")

    for png_name in ("p95_latency_comparison.png", "throughput_ablation.png"):
        png_path = os.path.join(RESULTS_DIR, png_name)
        if not os.path.isfile(png_path):
            print(f"[FAIL] Missing plot: {png_path}")
            ok = False
        else:
            with open(png_path, "rb") as fh:
                header = fh.read(8)
            if header != b"\x89PNG\r\n\x1a\n":
                print(f"[FAIL] Invalid PNG header in {png_path}")
                ok = False
            else:
                print(f"[PASS] Plot verified: results/{png_name} ({os.path.getsize(png_path)} bytes)")

    present_ev = [e for e in EXPECTED_EVIDENCE if os.path.isfile(os.path.join(EVIDENCE_DIR, e))]
    missing_ev = [e for e in EXPECTED_EVIDENCE if e not in present_ev]
    if missing_ev:
        print(f"[WARN] Pending evidence screenshots ({len(present_ev)}/4 present): missing {missing_ev}")
    else:
        print("[PASS] All 4 evidence screenshots present.")

    return ok


def verify_live():
    """Verify live MySQL & MongoDB containers and covered index execution plan."""
    import mysql.connector
    from pymongo import MongoClient

    ok = True
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        cur = conn.cursor()
        cur.execute("SELECT VERSION();")
        mysql_ver = cur.fetchone()[0]
        cur.close()
        conn.close()
        print(f"[PASS] MySQL connected (version {mysql_ver}).")
    except Exception as exc:
        print(f"[FAIL] MySQL connection failed: {exc}")
        ok = False

    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        info = client.server_info()
        db = client[MONGO_DB_NAME]
        print(f"[PASS] MongoDB connected (version {info.get('version')}).")

        if "orders_proposed" in db.list_collection_names():
            exp = db.orders_proposed.find(
                {"product_category": "Electronics", "amount": {"$gt": 100}},
                {"_id": 0, "product_category": 1, "amount": 1},
            ).limit(50).explain()
            exec_stats = exp.get("executionStats", {})
            docs_examined = exec_stats.get("totalDocsExamined")
            winning = str(exp.get("queryPlanner", {}).get("winningPlan", {}))
            if docs_examined == 0 and "PROJECTION_COVERED" in winning:
                print("[PASS] Covered compound query confirmed (totalDocsExamined=0, PROJECTION_COVERED).")
            else:
                print(f"[WARN] Query plan check: totalDocsExamined={docs_examined}, winningPlan={winning}")
        else:
            print("[WARN] Collection 'orders_proposed' not found yet; run benchmark.py first to inspect explain().")
        client.close()
    except Exception as exc:
        print(f"[FAIL] MongoDB connection failed: {exc}")
        ok = False

    return ok


def main():
    parser = argparse.ArgumentParser(description="Verify DBMS-Benchmark repository.")
    parser.add_argument("--live", action="store_true", help="Also verify live MySQL/MongoDB containers.")
    args = parser.parse_args()

    static_ok = verify_static()
    live_ok = verify_live() if args.live else True
    sys.exit(0 if (static_ok and live_ok) else 1)


if __name__ == "__main__":
    main()
