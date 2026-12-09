import mysql.connector
from pymongo import MongoClient
from config import MYSQL_CONFIG, MONGO_URI, MONGO_DB_NAME

def init_mysql():
    print("Initializing MySQL table...")
    conn = mysql.connector.connect(
        host=MYSQL_CONFIG['host'],
        user=MYSQL_CONFIG['user'],
        password=MYSQL_CONFIG['password'],
        port=MYSQL_CONFIG['port']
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
    conn.commit()
    cursor.close()
    conn.close()
    print("MySQL table 'orders' initialized.")

def init_mongo():
    print("Initializing MongoDB collection...")
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    db.orders.drop()
    db.orders.create_index([("product_category", 1)])
    print("MongoDB 'orders' collection initialized.")

if __name__ == "__main__":
    init_mysql()
    init_mongo()