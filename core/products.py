from core import categories as category_core
from core import sub_categories as sub_category_core
from core import suppliers as supplier_core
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


def _resolve_sub_category_id(business_id, category_id, data):
    if "sub_category_id" in data:
        return data.get("sub_category_id")

    sub_category_name = (data.get("sub_category") or "").strip()
    if not sub_category_name:
        return None

    sub_category = sub_category_core.get_or_create(business_id, category_id, sub_category_name)
    return sub_category["id"] if sub_category else None


def _resolve_supplier_id(business_id, data):
    if "supplier_id" in data:
        return data.get("supplier_id")

    supplier_name = (data.get("supplier_name") or "").strip()
    if not supplier_name:
        return None

    supplier = supplier_core.get_or_create(business_id, supplier_name)
    return supplier["id"] if supplier else None


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.purchase_price, p.supplier_name, s.name AS supplier_name_resolved,
                       p.supplier_id, p.stock, p.initial_stock, p.unit,
                       p.image_path, p.category_id, c.name AS category,
                       p.sub_category_id, sc.name AS sub_category
                FROM products p
                LEFT JOIN categories c ON c.id = p.category_id
                LEFT JOIN sub_categories sc ON sc.id = p.sub_category_id
                LEFT JOIN suppliers s ON s.id = p.supplier_id
                WHERE p.business_id = %s AND p.active = TRUE
                ORDER BY CASE WHEN c.name IS NULL THEN 1 ELSE 0 END, c.name, p.name
            """, (business_id,))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_barcode(barcode):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.barcode, p.price, p.purchase_price, p.supplier_name, s.name AS supplier_name_resolved,
                       p.supplier_id, p.stock, p.initial_stock, p.unit,
                       p.image_path, p.business_id, p.category_id, c.name AS category,
                       p.sub_category_id, sc.name AS sub_category
                FROM products p
                LEFT JOIN categories c ON c.id = p.category_id
                LEFT JOIN sub_categories sc ON sc.id = p.sub_category_id
                LEFT JOIN suppliers s ON s.id = p.supplier_id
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


def search(query, business_id, category_id=None, sub_category_id=None, supplier_id=None, min_price=None, max_price=None, min_stock=None, max_stock=None):
    like = f"%{query}%"
    name_match = "LOWER(p.name) LIKE LOWER(%s)" if is_sqlite() else "p.name ILIKE %s"
    barcode_match = "LOWER(p.barcode) LIKE LOWER(%s)" if is_sqlite() else "p.barcode ILIKE %s"

    where_conditions = [
        "p.business_id = %s",
        "p.active = TRUE",
        f"({name_match} OR {barcode_match})"
    ]
    params = [business_id, like, like]

    if category_id:
        where_conditions.append("p.category_id = %s")
        params.append(category_id)

    if supplier_id:
        where_conditions.append("p.supplier_id = %s")
        params.append(supplier_id)

    if sub_category_id:
        where_conditions.append("p.sub_category_id = %s")
        params.append(sub_category_id)

    if min_price is not None:
        where_conditions.append("p.price >= %s")
        params.append(min_price)

    if max_price is not None:
        where_conditions.append("p.price <= %s")
        params.append(max_price)

    if min_stock is not None:
        where_conditions.append("p.stock >= %s")
        params.append(min_stock)

    if max_stock is not None:
        where_conditions.append("p.stock <= %s")
        params.append(max_stock)

    sql = f"""
        SELECT p.id, p.name, p.barcode, p.price, p.purchase_price, p.supplier_name, s.name AS supplier_name_resolved,
               p.supplier_id, p.stock, p.initial_stock, p.unit,
               p.image_path, p.category_id, c.name AS category,
               p.sub_category_id, sc.name AS sub_category
        FROM products p
        LEFT JOIN categories c ON c.id = p.category_id
        LEFT JOIN sub_categories sc ON sc.id = p.sub_category_id
        LEFT JOIN suppliers s ON s.id = p.supplier_id
        WHERE {' AND '.join(where_conditions)}
        ORDER BY CASE WHEN c.name IS NULL THEN 1 ELSE 0 END, c.name, p.name
        LIMIT 100
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, tuple(params))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def create(data):
    category_id = _resolve_category_id(data["business_id"], data)
    sub_category_id = None
    if category_id:
        sub_category_id = _resolve_sub_category_id(data["business_id"], category_id, data)
    supplier_id = _resolve_supplier_id(data["business_id"], data)

    with get_conn() as conn:
        with conn.cursor() as cur:
            params = (
                data["business_id"],
                category_id,
                data["name"],
                data.get("barcode"),
                data["price"],
                data.get("purchase_price", 0.0),
                data.get("supplier_name"),
                supplier_id,
                data.get("stock", 0),
                data.get("initial_stock", 0),
                data.get("unit", "pcs"),
                data.get("image_path"),
                sub_category_id,
            )
            if is_sqlite():
                cur.execute("""
                    INSERT INTO products
                        (business_id, category_id, name, barcode, price, purchase_price, supplier_name, supplier_id, stock, initial_stock, unit, image_path, sub_category_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, params)
                return {
                    "id": cur.lastrowid,
                    "name": data["name"],
                    "price": data["price"],
                    "purchase_price": data.get("purchase_price", 0.0),
                    "supplier_name": data.get("supplier_name"),
                    "supplier_id": supplier_id,
                    "stock": data.get("stock", 0),
                    "initial_stock": data.get("initial_stock", 0),
                    "image_path": data.get("image_path"),
                    "category_id": category_id,
                    "sub_category_id": sub_category_id,
                }

            cur.execute("""
                INSERT INTO products
                    (business_id, category_id, name, barcode, price, purchase_price, supplier_name, supplier_id, stock, initial_stock, unit, image_path, sub_category_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, name, price, purchase_price, supplier_name, supplier_id, stock, initial_stock, image_path, category_id, sub_category_id
            """, params)
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))


def update(product_id, data):
    fields, values = [], []

    # Handle category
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

    # Handle sub_category (only if category_id is known)
    if "sub_category" in data or "sub_category_id" in data:
        # Need to get category_id for this product
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT category_id FROM products WHERE id = %s", (product_id,))
                row = cur.fetchone()
                current_category_id = row[0] if row else None

        if "sub_category_id" in data:
            sub_category_id = data.get("sub_category_id")
        else:
            business_id = data.get("business_id")
            if business_id is None:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT business_id FROM products WHERE id = %s", (product_id,))
                        row = cur.fetchone()
                        business_id = row[0] if row else None
            sub_category_id = _resolve_sub_category_id(business_id, current_category_id, data) if business_id is not None and current_category_id is not None else None
        fields.append("sub_category_id = %s")
        values.append(sub_category_id)

    # Handle supplier
    if "supplier_name" in data or "supplier_id" in data:
        if "supplier_id" in data:
            supplier_id = data.get("supplier_id")
        else:
            business_id = data.get("business_id")
            if business_id is None:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT business_id FROM products WHERE id = %s", (product_id,))
                        row = cur.fetchone()
                        business_id = row[0] if row else None
            supplier_id = _resolve_supplier_id(business_id, data) if business_id is not None else None
        fields.append("supplier_id = %s")
        values.append(supplier_id)
        # Keep supplier_name for backward compatibility
        if "supplier_name" in data:
            fields.append("supplier_name = %s")
            values.append(data["supplier_name"])

    for key in ["name", "barcode", "price", "purchase_price", "stock", "initial_stock", "unit", "active", "image_path"]:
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