import psycopg2
import os
from werkzeug.security import generate_password_hash

DB_HOST = os.environ.get("DB_HOST", "timescaledb-svc")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASS = os.environ.get("DB_PASS", "postgres")
DB_NAME = os.environ.get("DB_NAME", "postgres")

def fix_users():
    conn = psycopg2.connect(host=DB_HOST, port=5432, user=DB_USER, password=DB_PASS, dbname=DB_NAME)
    cur = conn.cursor()
    
    cur.execute("DELETE FROM users;")
    
    admin_hash = generate_password_hash("adminpass")
    worker_hash = generate_password_hash("workerpass")
    
    cur.execute("INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)", ('admin', admin_hash, 'admin'))
    cur.execute("INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)", ('worker', worker_hash, 'worker'))
    
    conn.commit()
    cur.close()
    conn.close()
    print("Users fixed successfully.")

if __name__ == '__main__':
    fix_users()
