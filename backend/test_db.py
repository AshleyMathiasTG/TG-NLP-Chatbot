#!/usr/bin/env python3
"""Quick PostgreSQL connectivity test for Rosendin Electric database."""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

try:
    import psycopg2
except ImportError:
    print("Install dependencies: pip install psycopg2-binary python-dotenv")
    sys.exit(1)

host = os.getenv("DB_HOST", "localhost")
port = int(os.getenv("DB_PORT", "5432"))
user = os.getenv("DB_USER", "postgres")
password = os.getenv("DB_PASSWORD", "")
dbname = os.getenv("DB_NAME", "rosendin_electric")

print(f"Connecting to {host}:{port}/{dbname} as {user}...")
try:
    conn = psycopg2.connect(
        host=host, port=port, user=user, password=password, dbname=dbname
    )
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'"
    )
    n_tables = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM projects")
    n_projects = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM employees")
    n_employees = cur.fetchone()[0]
    print(f"OK — {n_tables} tables, {n_projects} projects, {n_employees} employees")
    cur.close()
    conn.close()
except Exception as e:
    print(f"FAILED: {e}")
    print("Ensure PostgreSQL is running and run: python migrations/init_db.py")
    sys.exit(1)
