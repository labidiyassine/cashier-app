from core.db import get_conn


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name FROM categories WHERE business_id = %s ORDER BY name",
                (business_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_name(business_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name FROM categories WHERE business_id = %s AND LOWER(name) = LOWER(%s)",
                (business_id, cleaned),
            )
            row = cur.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def create(business_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    existing = get_by_name(business_id, cleaned)
    if existing:
        return existing

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO categories (business_id, name) VALUES (%s, %s)",
                (business_id, cleaned),
            )
            return {"id": cur.lastrowid, "name": cleaned}


def get_or_create(business_id, name):
    category = get_by_name(business_id, name)
    if category:
        return category
    return create(business_id, name)


def update(category_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return False

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE categories SET name = %s WHERE id = %s",
                (cleaned, category_id),
            )
            return cur.rowcount > 0


def delete(category_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM categories WHERE id = %s",
                (category_id,),
            )
            return cur.rowcount > 0