"""
Run a .sql migration file against the configured database using psycopg2
(no need for psql.exe to be on PATH).

Usage (from the project root, with the venv activated):
    python database/run_migration.py database/migrations/002_add_product_image.sql
"""
import sys
import os

# Allow running this script directly (adds project root to sys.path)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg2
from config.settings import DB_CONFIG


def run_migration(sql_path):
    with open(sql_path, "r", encoding="utf-8") as f:
        sql = f.read()

    conn = psycopg2.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        database=DB_CONFIG["database"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
    )
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(sql)
        print(f"[OK] Migration applied: {sql_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python database/run_migration.py <path_to_sql_file>")
        sys.exit(1)
    run_migration(sys.argv[1])
