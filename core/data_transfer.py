"""
Export / import business data.

The export produces a self-contained ``.posbak`` ZIP archive containing a
``data.json`` snapshot of every table that belongs to a business (categories,
products, sales, sale items, app settings, users, suppliers, sub_categories and the business record) plus
all referenced product/logo images. Restaurant mode data (categories, tables,
orders, order items) is also included.

Import performs a *merge* into the target business so it is safe to run on a
live database:

* Users are inserted only when their id is not already present (preserves
  cashier names referenced by sales).
* Categories are matched by name and (re)created in the target business.
* Sub-categories are matched by name+category and (re)created.
* Suppliers are matched by name and (re)created.
* Products are matched by barcode (falling back to name) and updated in place
  if they already exist, otherwise created.
* Sales and their items are appended with fresh ids; product references are
  remapped to the imported products when possible.
* Restaurant categories, tables, orders, and order items are imported with
  fresh IDs and remapped references.
* App settings are applied to the current business.
"""

import json
import os
import shutil
import zipfile
from contextlib import contextmanager
from datetime import datetime
from tempfile import TemporaryDirectory

from core.db import get_conn, is_sqlite
from core import categories as category_core
from core import products as product_core
from core import suppliers as supplier_core
from core import sub_categories as sub_category_core
from core import app_settings
from core.images import PROJECT_ROOT, resolve_image_path

EXPORT_FORMAT = "pos-backup"
EXPORT_VERSION = 1
BACKUP_EXTENSION = ".posbak"


def export_sqlite_db(output_path):
    """Export the raw SQLite database file directly.

    This creates a complete copy of the SQLite database including all businesses,
    users, and data. Only works when using SQLite backend.
    """
    from core.db import is_sqlite, sqlite_path

    if not is_sqlite():
        raise ValueError("SQLite database export is only available when using SQLite backend.")

    src = sqlite_path()
    if not src or not os.path.exists(src):
        raise ValueError("SQLite database file not found.")

    shutil.copyfile(src, output_path)
    return output_path


def import_sqlite_db(input_path):
    """Import a raw SQLite database file.

    This replaces the entire database with the backup. Only works when using SQLite backend.
    WARNING: This will overwrite ALL data for ALL businesses!
    """
    from core.db import is_sqlite, sqlite_path, close

    if not is_sqlite():
        raise ValueError("SQLite database import is only available when using SQLite backend.")

    if not os.path.exists(input_path):
        raise ValueError("Backup database file not found.")

    # Close existing connections
    close()

    dest = sqlite_path()
    if not dest:
        raise ValueError("Cannot determine destination database path.")

    # Backup current database first (optional safety)
    backup_path = dest + ".pre_import_backup"
    if os.path.exists(dest):
        shutil.copyfile(dest, backup_path)

    # Copy the imported database
    shutil.copyfile(input_path, dest)

    return True


# ── Serialization helpers ─────────────────────────────────────────────────────

def _json_default(obj):
    if isinstance(obj, (datetime,)):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


# ── Table introspection ──────────────────────────────────────────────────────

def _table_columns(cur, table):
    """Return the list of column names for ``table`` on the active backend."""
    if is_sqlite():
        cur.execute(f"PRAGMA table_info({table})")
        return [r[1] for r in cur.fetchall()]
    cur.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = %s",
        (table,),
    )
    return [r[0] for r in cur.fetchall()]


def _fetch(cur, sql, params=()):
    cur.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def _safe_insert(cur, table, row, target_cols):
    """Insert ``row`` into ``table`` keeping only columns that exist there."""
    keys = [k for k in row.keys() if k in target_cols]
    if not keys:
        return None
    cols = ", ".join(keys)
    placeholders = ", ".join(["%s"] * len(keys))
    values = [row[k] for k in keys]
    cur.execute(
        f"INSERT INTO {table} ({cols}) VALUES ({placeholders})",
        values,
    )
    try:
        return cur.lastrowid
    except Exception:
        return None


# ── Export ─────────────────────────────────────────────────────────────────────

def export_business_data(business_id, output_path):
    """Write a complete backup of ``business_id`` to ``output_path`` (.posbak)."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            business = _fetch(cur, "SELECT * FROM businesses WHERE id = %s", (business_id,))
            users = _fetch(cur, "SELECT * FROM users")
            categories = _fetch(cur, "SELECT * FROM categories WHERE business_id = %s", (business_id,))
            sub_categories = _fetch(cur, "SELECT * FROM sub_categories WHERE business_id = %s", (business_id,))
            suppliers = _fetch(cur, "SELECT * FROM suppliers WHERE business_id = %s", (business_id,))
            products = _fetch(cur, "SELECT * FROM products WHERE business_id = %s", (business_id,))
            sales = _fetch(cur, "SELECT * FROM sales WHERE business_id = %s", (business_id,))
            settings = _fetch(cur, "SELECT * FROM app_settings WHERE business_id = %s", (business_id,))

            sale_ids = [s["id"] for s in sales]
            sale_items = []
            if sale_ids:
                placeholders = ", ".join(["%s"] * len(sale_ids))
                sale_items = _fetch(
                    cur,
                    f"SELECT * FROM sale_items WHERE sale_id IN ({placeholders})",
                    tuple(sale_ids),
                )

            # Restaurant mode tables (only if they exist)
            restaurant_categories = []
            restaurant_tables = []
            restaurant_orders = []
            restaurant_order_items = []
            try:
                restaurant_categories = _fetch(cur, "SELECT * FROM restaurant_categories WHERE business_id = %s", (business_id,))
                restaurant_tables = _fetch(cur, "SELECT * FROM restaurant_tables WHERE business_id = %s", (business_id,))
                restaurant_orders = _fetch(cur, "SELECT * FROM restaurant_orders WHERE business_id = %s", (business_id,))
                order_ids = [o["id"] for o in restaurant_orders]
                if order_ids:
                    placeholders = ", ".join(["%s"] * len(order_ids))
                    restaurant_order_items = _fetch(
                        cur,
                        f"SELECT * FROM restaurant_order_items WHERE order_id IN ({placeholders})",
                        tuple(order_ids),
                    )
            except Exception:
                # Tables might not exist if restaurant mode was never enabled
                pass

    # Build the image manifest (relative path -> filename)
    images_manifest = []
    seen = set()
    for rec in list(products) + list(settings):
        rel = rec.get("image_path") or rec.get("logo_path")
        if not rel or rel in seen:
            continue
        full = resolve_image_path(rel)
        if full and os.path.exists(full):
            images_manifest.append({"relative_path": rel, "filename": os.path.basename(full)})
            seen.add(rel)

    payload = {
        "format": EXPORT_FORMAT,
        "version": EXPORT_VERSION,
        "exported_at": datetime.now().isoformat(),
        "business_id": business_id,
        "business": business,
        "users": users,
        "categories": categories,
        "sub_categories": sub_categories,
        "suppliers": suppliers,
        "products": products,
        "sales": sales,
        "sale_items": sale_items,
        "app_settings": settings,
        "restaurant_categories": restaurant_categories,
        "restaurant_tables": restaurant_tables,
        "restaurant_orders": restaurant_orders,
        "restaurant_order_items": restaurant_order_items,
        "images": images_manifest,
    }

    with TemporaryDirectory() as tmp:
        data_json = os.path.join(tmp, "data.json")
        with open(data_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, default=_json_default, ensure_ascii=False, indent=2)

        images_dir = os.path.join(tmp, "images")
        os.makedirs(images_dir, exist_ok=True)
        for entry in images_manifest:
            src = resolve_image_path(entry["relative_path"])
            if src and os.path.exists(src):
                try:
                    shutil.copyfile(src, os.path.join(images_dir, entry["filename"]))
                except Exception:
                    pass

        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(data_json, "data.json")
            for entry in images_manifest:
                fp = os.path.join(images_dir, entry["filename"])
                if os.path.exists(fp):
                    zf.write(fp, os.path.join("images", entry["filename"]))

    return output_path


# ── Import ─────────────────────────────────────────────────────────────────────

def import_business_data(business_id, input_path):
    """Merge the backup at ``input_path`` into ``business_id``."""
    if not (input_path and os.path.exists(input_path) and zipfile.is_zipfile(input_path)):
        raise ValueError("The selected file is not a valid POS backup archive.")

    with TemporaryDirectory() as tmp:
        with zipfile.ZipFile(input_path, "r") as zf:
            zf.extractall(tmp)

        data_json = os.path.join(tmp, "data.json")
        if not os.path.exists(data_json):
            raise ValueError("The backup archive is missing its data file.")

        with open(data_json, "r", encoding="utf-8") as f:
            payload = json.load(f)

        if payload.get("format") != EXPORT_FORMAT:
            raise ValueError("Unrecognised backup format.")

        # Restore images into their original relative locations
        images_tmp = os.path.join(tmp, "images")
        for entry in payload.get("images", []):
            src = os.path.join(images_tmp, entry["filename"])
            if os.path.exists(src):
                dest = os.path.join(PROJECT_ROOT, entry["relative_path"])
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(src, dest)

        with get_conn() as conn:
            with conn.cursor() as cur:
                # Users: only add those that do not already exist
                cur.execute("SELECT id FROM users")
                existing_users = {r[0] for r in cur.fetchall()}
                user_cols = _table_columns(cur, "users")
                for u in payload.get("users", []):
                    if u.get("id") in existing_users:
                        continue
                    _safe_insert(cur, "users", u, user_cols)

                # Categories: remap old id -> new id by name
                old_cat_id_to_name = {c["id"]: c.get("name") for c in payload.get("categories", [])}
                new_cat_id_by_name = {}
                for c in payload.get("categories", []):
                    cat = category_core.get_or_create(business_id, c.get("name"))
                    if cat:
                        new_cat_id_by_name[c.get("name")] = cat["id"]

                # Sub-categories: remap old id -> new id by name + category
                old_sub_cat_id_to_name = {c["id"]: (c.get("name"), c.get("category_id")) for c in payload.get("sub_categories", [])}
                new_sub_cat_id_by_name = {}
                for c in payload.get("sub_categories", []):
                    old_cat_id = c.get("category_id")
                    cat_name = old_cat_id_to_name.get(old_cat_id)
                    new_cat_id = new_cat_id_by_name.get(cat_name) if cat_name else None
                    if new_cat_id:
                        sub_cat = sub_category_core.get_or_create(business_id, new_cat_id, c.get("name"))
                        if sub_cat:
                            new_sub_cat_id_by_name[c["id"]] = sub_cat["id"]

                # Suppliers: remap old id -> new id by name
                old_sup_id_to_name = {s["id"]: s.get("name") for s in payload.get("suppliers", [])}
                new_sup_id_by_name = {}
                for s in payload.get("suppliers", []):
                    sup = supplier_core.get_or_create(
                        business_id,
                        s.get("name"),
                        s.get("telephone"),
                        s.get("address"),
                        s.get("email"),
                    )
                    if sup:
                        new_sup_id_by_name[s.get("name")] = sup["id"]

                # Products: upsert by barcode/name, remap ids
                cur.execute(
                    "SELECT id, barcode, name FROM products WHERE business_id = %s",
                    (business_id,),
                )
                existing_products = {(r[1] or None, r[2]): r[0] for r in cur.fetchall()}
                product_remap = {}
                for p in payload.get("products", []):
                    name = p.get("name")
                    barcode = p.get("barcode")
                    cat_name = old_cat_id_to_name.get(p.get("category_id"))
                    new_cat_id = new_cat_id_by_name.get(cat_name) if cat_name else None

                    # Handle sub_category
                    old_sub_cat_id = p.get("sub_category_id")
                    new_sub_cat_id = None
                    if old_sub_cat_id in new_sub_cat_id_by_name:
                        new_sub_cat_id = new_sub_cat_id_by_name[old_sub_cat_id]

                    # Handle supplier
                    old_sup_id = p.get("supplier_id")
                    new_sup_id = None
                    if old_sup_id:
                        sup_name = old_sup_id_to_name.get(old_sup_id)
                        if sup_name and sup_name in new_sup_id_by_name:
                            new_sup_id = new_sup_id_by_name[sup_name]
                    # Fallback to supplier_name for backward compatibility
                    elif p.get("supplier_name") and p.get("supplier_name") in new_sup_id_by_name:
                        new_sup_id = new_sup_id_by_name[p.get("supplier_name")]

                    key = (barcode or None, name)
                    prod_data = {
                        "business_id": business_id,
                        "name": name,
                        "barcode": barcode,
                        "price": p.get("price", 0),
                        "purchase_price": p.get("purchase_price", 0),
                        "supplier_name": p.get("supplier_name"),
                        "supplier_id": new_sup_id,
                        "stock": p.get("stock", 0),
                        "initial_stock": p.get("initial_stock", 0),
                        "unit": p.get("unit", "pcs"),
                        "image_path": p.get("image_path"),
                        "category_id": new_cat_id,
                        "sub_category_id": new_sub_cat_id,
                    }
                    existing_id = existing_products.get(key)
                    if existing_id is not None:
                        product_core.update(existing_id, prod_data)
                        product_remap[p["id"]] = existing_id
                    else:
                        created = product_core.create(prod_data)
                        product_remap[p["id"]] = created["id"]

                # Sales + sale items: append with fresh ids
                sale_cols = _table_columns(cur, "sales")
                item_cols = _table_columns(cur, "sale_items")
                for s in payload.get("sales", []):
                    sale_data = {k: v for k, v in s.items() if k != "id"}
                    sale_data["business_id"] = business_id
                    new_sale_id = _safe_insert(cur, "sales", sale_data, sale_cols)
                    for item in payload.get("sale_items", []):
                        if item.get("sale_id") != s["id"]:
                            continue
                        item_data = {k: v for k, v in item.items() if k not in ("id", "sale_id")}
                        item_data["sale_id"] = new_sale_id
                        old_pid = item.get("product_id")
                        if old_pid in product_remap:
                            item_data["product_id"] = product_remap[old_pid]
                        _safe_insert(cur, "sale_items", item_data, item_cols)

                # Restaurant tables: remap old id -> new id by name
                rest_table_cols = _table_columns(cur, "restaurant_tables")
                old_rest_table_id_to_name = {t["id"]: t.get("name") for t in payload.get("restaurant_tables", [])}
                new_rest_table_id_by_name = {}
                for t in payload.get("restaurant_tables", []):
                    table_data = {k: v for k, v in t.items() if k != "id"}
                    table_data["business_id"] = business_id
                    new_table_id = _safe_insert(cur, "restaurant_tables", table_data, rest_table_cols)
                    if new_table_id:
                        new_rest_table_id_by_name[t.get("name")] = new_table_id

                # Restaurant orders: append with fresh ids
                rest_order_cols = _table_columns(cur, "restaurant_orders")
                rest_order_item_cols = _table_columns(cur, "restaurant_order_items")
                for o in payload.get("restaurant_orders", []):
                    order_data = {k: v for k, v in o.items() if k != "id"}
                    order_data["business_id"] = business_id
                    old_table_id = o.get("table_id")
                    if old_table_id in new_rest_table_id_by_name:
                        order_data["table_id"] = new_rest_table_id_by_name[old_table_id]
                    new_order_id = _safe_insert(cur, "restaurant_orders", order_data, rest_order_cols)
                    for item in payload.get("restaurant_order_items", []):
                        if item.get("order_id") != o["id"]:
                            continue
                        item_data = {k: v for k, v in item.items() if k not in ("id", "order_id")}
                        item_data["order_id"] = new_order_id
                        old_pid = item.get("product_id")
                        if old_pid in product_remap:
                            item_data["product_id"] = product_remap[old_pid]
                        old_cat_id = item.get("category_id")
                        cat_name = old_cat_id_to_name.get(old_cat_id)
                        if cat_name and cat_name in new_cat_id_by_name:
                            item_data["category_id"] = new_cat_id_by_name[cat_name]
                        _safe_insert(cur, "restaurant_order_items", item_data, rest_order_item_cols)

                # App settings: merge into the current business
                for st in payload.get("app_settings", []):
                    allowed = [
                        "company_name", "fiscal_id", "language", "logo_path",
                        "day_started_at", "restaurant_mode", "tax",
                    ]
                    values = {k: st.get(k) for k in allowed if k in st}
                    if values:
                        try:
                            # Check if settings exist for this business
                            cur.execute("SELECT 1 FROM app_settings WHERE business_id = %s", (business_id,))
                            exists = cur.fetchone() is not None

                            set_clause = ", ".join(f"{k} = %s" for k in values.keys())
                            if exists:
                                cur.execute(
                                    f"UPDATE app_settings SET {set_clause} WHERE business_id = %s",
                                    tuple(list(values.values()) + [business_id]),
                                )
                            else:
                                cols = ", ".join(values.keys()) + ", business_id"
                                placeholders = ", ".join(["%s"] * (len(values) + 1))
                                cur.execute(
                                    f"INSERT INTO app_settings ({cols}) VALUES ({placeholders})",
                                    tuple(list(values.values()) + [business_id]),
                                )
                        except Exception:
                            # Fallback to app_settings if direct SQL fails
                            try:
                                app_settings.update_settings(business_id, **values)
                            except Exception:
                                pass

                # Business: keep the current business name/module in sync
                biz_rows = payload.get("business", [])
                if biz_rows and biz_rows[0].get("id") == business_id:
                    cur.execute(
                        "UPDATE businesses SET name = %s, module = %s WHERE id = %s",
                        (biz_rows[0].get("name"), biz_rows[0].get("module"), business_id),
                    )

    return True