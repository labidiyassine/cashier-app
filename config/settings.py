# ─── Database ────────────────────────────────────────────────────────────────
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "pos_db",
    "user": "pos_user",
    "password": "admin",  # change this later
}

# ─── App ─────────────────────────────────────────────────────────────────────
APP_NAME    = "POS System"
CURRENCY    = "TND"
TAX_RATE    = 0.19
RECEIPT_FOOTER = "Thank you!"

# ─── Active modules ──────────────────────────────────────────────────────────
ACTIVE_MODULES = ["market"]
DEFAULT_MODULE  = "market"