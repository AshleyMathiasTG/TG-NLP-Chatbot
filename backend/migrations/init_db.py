#!/usr/bin/env python3
"""
Initialize Rosendin Electric PostgreSQL database.

Usage (from backend/):
  python migrations/init_db.py --create-db
  python migrations/init_db.py --schema-only
  python migrations/init_db.py --seed-only
  python migrations/init_db.py

Requires: psycopg2-binary, DB_* env vars in .env
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "rosendin_electric")


def run_sql_file(cursor, path: Path):
    print(f"Running {path.name}...")
    sql = path.read_text(encoding="utf-8")
    cursor.execute(sql)
    print(f"  Done: {path.name}")


def create_database():
    print(f"Creating database '{DB_NAME}' if not exists...")
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname="postgres",
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    if cur.fetchone():
        print(f"  Database '{DB_NAME}' already exists.")
    else:
        cur.execute(f'CREATE DATABASE "{DB_NAME}"')
        print(f"  Created database '{DB_NAME}'.")
    cur.close()
    conn.close()


def apply_schema():
    schema_path = MIGRATIONS_DIR / "rosendin_schema.sql"
    if not schema_path.exists():
        raise FileNotFoundError(schema_path)
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME,
    )
    conn.autocommit = True
    cur = conn.cursor()
    run_sql_file(cur, schema_path)
    cur.close()
    conn.close()


def apply_seed():
    seed_path = MIGRATIONS_DIR / "rosendin_seed.sql"
    if not seed_path.exists():
        gen_script = MIGRATIONS_DIR / "generate_rosendin_seed.py"
        if gen_script.exists():
            print("rosendin_seed.sql not found — generating...")
            subprocess.run([sys.executable, str(gen_script)], check=True)
        else:
            raise FileNotFoundError(
                f"Missing {seed_path}. Run: python migrations/generate_rosendin_seed.py"
            )
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME,
    )
    conn.autocommit = True
    cur = conn.cursor()
    run_sql_file(cur, seed_path)
    cur.close()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Initialize Rosendin PostgreSQL database")
    parser.add_argument("--create-db", action="store_true", help="Create DB_NAME on server")
    parser.add_argument("--schema-only", action="store_true", help="Apply schema DDL only")
    parser.add_argument("--seed-only", action="store_true", help="Apply seed data only")
    args = parser.parse_args()

    if args.create_db:
        create_database()

    if args.seed_only:
        apply_seed()
        return

    if args.schema_only:
        apply_schema()
        return

    # Full init
    create_database()
    apply_schema()
    apply_seed()
    print("\nDatabase initialization complete.")
    print(f"  Host: {DB_HOST}:{DB_PORT}")
    print(f"  Database: {DB_NAME}")


if __name__ == "__main__":
    main()
