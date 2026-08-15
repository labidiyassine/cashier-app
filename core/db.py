import os
import sqlite3
import sys
from contextlib import contextmanager

_pool = None
_use_sqlite = True
_sqlite_path = None


class _SQLiteCursor:
    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql, params=None):
        sql2 = sql.replace("%s", "?")
        return self._cur.execute(sql2, params or ())

    def executemany(self, sql, seq_of_params):
        sql2 = sql.replace("%s", "?")
        return self._cur.executemany(sql2, seq_of_params)

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def description(self):
        return self._cur.description

    @property
    def rowcount(self):
        return self._cur.rowcount

    @property
    def lastrowid(self):
        return self._cur.lastrowid

    def __iter__(self):
        return iter(self._cur)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _SQLiteConnProxy:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return _SQLiteCursor(self._conn.cursor())

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        try:
            return self._conn.close()
        except Exception:
            return None


def _create_schema(conn):
    """Create the full SQLite schema (idempotent -- uses CREATE TABLE IF NOT EXISTS).

    Runs on every db.init() call so that any pre-existing database file is
    brought up to date with all tables (e.g. when an old DB is missing newly
    added tables like `suppliers` or `sub_categories`).
    """
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()
    # Create sqlite-compatible schema with all migrations applied
    cur.executescript(r"""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        pin TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'cashier',
        active INTEGER NOT NULL DEFAULT 1,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS businesses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        module TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        telephone TEXT,
        address TEXT,
        email TEXT,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS sub_categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        category_id INTEGER,
        name TEXT NOT NULL,
        barcode TEXT UNIQUE,
        price REAL NOT NULL DEFAULT 0,
        stock INTEGER NOT NULL DEFAULT 0,
        initial_stock INTEGER NOT NULL DEFAULT 0,
        unit TEXT NOT NULL DEFAULT 'pcs',
        active INTEGER NOT NULL DEFAULT 1,
        image_path TEXT,
        supplier_id INTEGER,
        sub_category_id INTEGER,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE SET NULL,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL,
        FOREIGN KEY(sub_category_id) REFERENCES sub_categories(id) ON DELETE SET NULL
    );

    CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);
    CREATE INDEX IF NOT EXISTS idx_products_business_id ON products(business_id);
    CREATE INDEX IF NOT EXISTS idx_products_supplier_id ON products(supplier_id);
    CREATE INDEX IF NOT EXISTS idx_products_sub_category_id ON products(sub_category_id);

    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        cashier_id INTEGER NOT NULL,
        total REAL NOT NULL,
        tax REAL NOT NULL DEFAULT 0,
        discount REAL NOT NULL DEFAULT 0,
        payment_method TEXT NOT NULL DEFAULT 'cash',
        cash_given REAL,
        change_due REAL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id),
        FOREIGN KEY(cashier_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        quantity REAL NOT NULL,
        unit_price REAL NOT NULL,
        subtotal REAL NOT NULL,
        FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE,
        FOREIGN KEY(product_id) REFERENCES products(id)
    );

    CREATE TABLE IF NOT EXISTS app_settings (
        business_id INTEGER PRIMARY KEY,
        company_name TEXT,
        fiscal_id TEXT,
        language TEXT NOT NULL DEFAULT 'en',
        logo_path TEXT,
        day_started_at DATETIME,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
    );

    INSERT OR IGNORE INTO users (id, name, pin, role) VALUES (1, 'Admin', '0000', 'admin');
    INSERT OR IGNORE INTO businesses (id, name, module) VALUES (1, 'My Market', 'market');
    """)
    conn.commit()


def _init_sqlite(db_file):
    os.makedirs(os.path.dirname(db_file), exist_ok=True)
    conn = sqlite3.connect(db_file)
    _create_schema(conn)
    conn.close()


def init():
    """Initialize SQLite DB connection."""
    global _pool, _use_sqlite, _sqlite_path

    # Always use SQLite
    _pool = None
    _use_sqlite = True

    # Put DB next to the app so it travels with the app folder
    if getattr(sys, "frozen", False):
        app_dir = os.path.dirname(sys.executable)
    else:
        app_dir = os.path.dirname(os.path.abspath(__file__))
    db_dir = os.path.join(app_dir, "data")
    os.makedirs(db_dir, exist_ok=True)
    _sqlite_path = os.path.join(db_dir, "posapp.db")

    if not os.path.exists(_sqlite_path):
        bundled_db = None
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass:
                candidate = os.path.join(meipass, "database", "posapp.db")
                if os.path.exists(candidate):
                    bundled_db = candidate
        if bundled_db:
            import shutil
            shutil.copyfile(bundled_db, _sqlite_path)
            print(f"[DB] Copied bundled DB to {_sqlite_path}")
        else:
            _init_sqlite(_sqlite_path)
    else:
        # Database already exists — ensure schema is up-to-date
        conn = sqlite3.connect(_sqlite_path)
        _create_schema(conn)
        conn.close()
    print(f"[DB] Using SQLite DB at {_sqlite_path}")


@contextmanager
def get_conn():
    global _sqlite_path
    if not _sqlite_path:
        raise RuntimeError("SQLite DB not initialized. Call db.init() first.")
    conn = sqlite3.connect(_sqlite_path)
    conn.row_factory = sqlite3.Row
    proxy = _SQLiteConnProxy(conn)
    try:
        yield proxy
        proxy.commit()
    except Exception:
        proxy.rollback()
        raise
    finally:
        proxy.close()


def close():
    print("[DB] SQLite mode, nothing to close.")


def is_sqlite():
    return True


def sqlite_path():
    return _sqlite_path