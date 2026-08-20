#!/usr/bin/env python3
"""
Interactive PostgreSQL setup for Rosendin Electric.

What it does:
  1. Asks for (or reads) the Postgres superuser password.
  2. Tests connection.
  3. Optionally creates a dedicated app user (rosendin_app) with a known password.
  4. Creates the database 'rosendin_electric'.
  5. Writes DB_* settings to backend/.env (preserves other lines).
  6. Applies schema + seed by calling init_db.py.

Run from inside the venv:
  python migrations/setup_postgres.py
"""
import argparse
import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = Path(__file__).resolve().parent
ENV_PATH = BACKEND_DIR / ".env"

try:
    import psycopg2
    from psycopg2 import sql
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
except ImportError:
    print("psycopg2 not installed. Activate the venv and run:")
    print("  pip install -r backend/requirements.txt")
    sys.exit(1)


def update_env_file(updates: dict):
    """Update .env file in place, preserving unrelated lines."""
    lines = []
    seen = set()
    if ENV_PATH.exists():
        for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*([A-Z_][A-Z0-9_]*)\s*=", raw)
            if m and m.group(1) in updates:
                key = m.group(1)
                lines.append(f"{key}={updates[key]}")
                seen.add(key)
            else:
                lines.append(raw)
    for key, val in updates.items():
        if key not in seen:
            lines.append(f"{key}={val}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  Updated {ENV_PATH}")


def test_connection(host, port, user, password, dbname="postgres"):
    try:
        conn = psycopg2.connect(
            host=host, port=port, user=user, password=password, dbname=dbname,
            connect_timeout=5,
        )
        conn.close()
        return True, ""
    except Exception as e:
        return False, str(e)


def create_role_and_db(super_pw, app_user, app_pw, db_name, host, port, super_user):
    conn = psycopg2.connect(
        host=host, port=port, user=super_user, password=super_pw, dbname="postgres"
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()

    if app_user and app_user != super_user:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,))
        if cur.fetchone():
            print(f"  Role '{app_user}' already exists. Updating password.")
            cur.execute(
                sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD %s").format(sql.Identifier(app_user)),
                (app_pw,),
            )
        else:
            cur.execute(
                sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD %s CREATEDB").format(
                    sql.Identifier(app_user)
                ),
                (app_pw,),
            )
            print(f"  Created role '{app_user}'.")

    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
    if cur.fetchone():
        print(f"  Database '{db_name}' already exists.")
    else:
        owner = app_user if app_user and app_user != super_user else super_user
        cur.execute(
            sql.SQL("CREATE DATABASE {} OWNER {}").format(
                sql.Identifier(db_name), sql.Identifier(owner)
            )
        )
        print(f"  Created database '{db_name}' (owner: {owner}).")

    if app_user and app_user != super_user:
        cur.execute(
            sql.SQL("GRANT ALL PRIVILEGES ON DATABASE {} TO {}").format(
                sql.Identifier(db_name), sql.Identifier(app_user)
            )
        )

    cur.close()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Interactive PostgreSQL setup for Rosendin DB")
    parser.add_argument("--host", default=os.getenv("DB_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "5432")))
    parser.add_argument("--super-user", default="postgres", help="Postgres superuser (default: postgres)")
    parser.add_argument("--app-user", default="postgres",
                        help="App DB user (default: reuse superuser). "
                             "Use e.g. 'rosendin_app' to create a dedicated user.")
    parser.add_argument("--db-name", default="rosendin_electric")
    parser.add_argument("--skip-init", action="store_true",
                        help="Skip schema+seed (just create user/db)")
    args = parser.parse_args()

    print("=" * 60)
    print("Rosendin Electric — PostgreSQL setup")
    print("=" * 60)
    print(f"  Host: {args.host}:{args.port}")
    print(f"  Superuser: {args.super_user}")
    print(f"  App user:  {args.app_user}")
    print(f"  Database:  {args.db_name}")
    print()

    super_pw = getpass.getpass(f"Password for '{args.super_user}' on {args.host}: ")
    if not super_pw:
        print("Password is required.")
        sys.exit(1)

    print("\nTesting connection...")
    ok, err = test_connection(args.host, args.port, args.super_user, super_pw)
    if not ok:
        print(f"  FAILED: {err}")
        print("\nTroubleshooting:")
        print("  - Is PostgreSQL running? (Services -> postgresql-x64-16)")
        print("  - Wrong password? See 'How to recover postgres password' in README.")
        print(f"  - Is port {args.port} correct? (Use --port to override)")
        sys.exit(1)
    print("  OK")

    if args.app_user and args.app_user != args.super_user:
        app_pw = getpass.getpass(f"Choose a new password for app user '{args.app_user}': ")
        if not app_pw:
            print("Password is required.")
            sys.exit(1)
    else:
        app_pw = super_pw

    print("\nCreating role and database...")
    try:
        create_role_and_db(
            super_pw, args.app_user, app_pw, args.db_name, args.host, args.port, args.super_user
        )
    except Exception as e:
        print(f"  FAILED: {e}")
        sys.exit(1)

    print("\nUpdating .env...")
    update_env_file({
        "DB_HOST": args.host,
        "DB_PORT": str(args.port),
        "DB_USER": args.app_user,
        "DB_PASSWORD": app_pw,
        "DB_NAME": args.db_name,
    })

    if args.skip_init:
        print("\nSkipping schema/seed (--skip-init). Run later:")
        print("  python migrations/init_db.py --schema-only")
        print("  python migrations/init_db.py --seed-only")
        return

    print("\nApplying schema + seed (this may take a minute)...")
    result = subprocess.run(
        [sys.executable, str(MIGRATIONS_DIR / "init_db.py")],
        cwd=str(BACKEND_DIR),
    )
    if result.returncode != 0:
        print("init_db.py failed.")
        sys.exit(result.returncode)

    print("\n" + "=" * 60)
    print("Done. Verify with: python test_db.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
