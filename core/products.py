from core.db import get_conn
from core.db import is_sqlite

def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit,
                       p.image_path, c.name AS category
                FROM products p
                LEFT JOIN categories c ON c.id = p.category_id
                WHERE p.business_id = %s AND p.active = TRUE
                ORDER BY p.name
            """, (business_id,))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

def get_by_barcode(barcode):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit,
                       p.image_path, p.business_id
                FROM products p
                WHERE p.barcode = %s AND p.active = TRUE
            """, (barcode,))
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, row))
            return None

def barcode_exists(barcode):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM products WHERE barcode = %s", (barcode,))
            return cur.fetchone() is not None

def search(query, business_id):
    like = f"%{query}%"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit, p.image_path
                FROM products p
                WHERE p.business_id = %s AND p.active = TRUE
                  AND (p.name ILIKE %s OR p.barcode ILIKE %s)
                ORDER BY p.name
                LIMIT 50
            """, (business_id, like, like))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

def create(data):
    with get_conn() as conn:
        with conn.cursor() as cur:
            params = (
                data["business_id"],
                data.get("category_id"),
                data["name"],
                data.get("barcode"),
                data["price"],
                data.get("stock", 0),
                data.get("unit", "pcs"),
                data.get("image_path"),
            )
            if is_sqlite():
                cur.execute("""
                    INSERT INTO products
                        (business_id, category_id, name, barcode, price, stock, unit, image_path)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, params)
                return {
                    "id": cur.lastrowid,
                    "name": data["name"],
                    "price": data["price"],
                    "stock": data.get("stock", 0),
                    "image_path": data.get("image_path"),
                }

            cur.execute("""
                INSERT INTO products
                    (business_id, category_id, name, barcode, price, stock, unit, image_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, name, price, stock, image_path
            """, params)
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))

def update(product_id, data):
    fields, values = [], []
    for key in ["name", "barcode", "price", "stock", "unit", "active", "image_path"]:
        if key in data:
            fields.append(f"{key} = %s")
            values.append(data[key])
    if not fields:
        return False
    values.append(product_id)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE products SET {', '.join(fields)} WHERE id = %s",
                values,
            )
            return cur.rowcount > 0

def remove(product_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE products SET active = FALSE WHERE id = %s",
                (product_id,),
            )
            return cur.rowcount > 0