MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'benchpassword',
    'database': 'benchmark_db',
    'port': 3306
}

MONGO_URI = "mongodb://localhost:27017/"
MONGO_DB_NAME = "benchmark_db"

RECORD_SCALES = [10000, 25000, 50000]
CONCURRENCY_THREADS = [1, 5, 10, 20]