from core import categories as category_core
from core.db import get_conn
from core.db import is_sqlite


def _resolve_category_id(business_id, data):
    if "category_id" in data:
        return data.get("category_id")

    category_name = (data.get("category") or "").strip()
    if not category_name:
        return None

    category = category_core.get_or_create(business_id, category_name)
    return category["id"] if category else None

def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit,
                       p.image_path, p.category_id, c.name AS category
                FROM products p
                LEFT JOIN categories c ON c.id = p.category_id
                WHERE p.business_id = %s AND p.active = TRUE
                ORDER BY CASE WHEN c.name IS NULL THEN 1 ELSE 0 END, c.name, p.name
            """, (business_id,))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

def get_by_barcode(barcode):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit,
                       p.image_path, p.business_id, p.category_id, c.name AS category
                FROM products p
                LEFT JOIN categories c ON c.id = p.category_id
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
    name_match = "LOWER(p.name) LIKE LOWER(%s)" if is_sqlite() else "p.name ILIKE %s"
    barcode_match = "LOWER(p.barcode) LIKE LOWER(%s)" if is_sqlite() else "p.barcode ILIKE %s"
    sql = f"""
        SELECT p.id, p.name, p.barcode, p.price, p.stock, p.unit,
               p.image_path, p.category_id, c.name AS category
        FROM products p
        LEFT JOIN categories c ON c.id = p.category_id
        WHERE p.business_id = %s AND p.active = TRUE
          AND ({name_match} OR {barcode_match})
        ORDER BY CASE WHEN c.name IS NULL THEN 1 ELSE 0 END, c.name, p.name
        LIMIT 50
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (business_id, like, like))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

def create(data):
    category_id = _resolve_category_id(data["business_id"], data)
    with get_conn() as conn:
        with conn.cursor() as cur:
            params = (
                data["business_id"],
                category_id,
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
                    "category_id": category_id,
                }

            cur.execute("""
                INSERT INTO products
                    (business_id, category_id, name, barcode, price, stock, unit, image_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, name, price, stock, image_path, category_id
            """, params)
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))

def update(product_id, data):
    fields, values = [], []
    if "category" in data or "category_id" in data:
        if "category_id" in data:
            category_id = data.get("category_id")
        else:
            business_id = data.get("business_id")
            if business_id is None:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT business_id FROM products WHERE id = %s", (product_id,))
                        row = cur.fetchone()
                        business_id = row[0] if row else None
            category_id = _resolve_category_id(business_id, data) if business_id is not None else None
        fields.append("category_id = %s")
        values.append(category_id)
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