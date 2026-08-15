from core.db import get_conn


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, category_id, name FROM sub_categories WHERE business_id = %s ORDER BY name",
                (business_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_category(business_id, category_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, category_id, name FROM sub_categories WHERE business_id = %s AND category_id = %s ORDER BY name",
                (business_id, category_id),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_id(sub_category_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, category_id, name FROM sub_categories WHERE id = %s",
                (sub_category_id,),
            )
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, row))
            return None


def get_by_name(business_id, category_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, category_id, name FROM sub_categories WHERE business_id = %s AND category_id = %s AND LOWER(name) = LOWER(%s)",
                (business_id, category_id, cleaned),
            )
            row = cur.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def create(business_id, category_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    existing = get_by_name(business_id, category_id, cleaned)
    if existing:
        return existing

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO sub_categories (business_id, category_id, name) VALUES (%s, %s, %s)",
                (business_id, category_id, cleaned),
            )
            return {"id": cur.lastrowid, "business_id": business_id, "category_id": category_id, "name": cleaned}


def get_or_create(business_id, category_id, name):
    sub_category = get_by_name(business_id, category_id, name)
    if sub_category:
        return sub_category
    return create(business_id, category_id, name)


def update(sub_category_id, name=None, category_id=None):
    fields, values = [], []
    if name is not None:
        fields.append("name = %s")
        values.append(name.strip() if name else None)
    if category_id is not None:
        fields.append("category_id = %s")
        values.append(category_id)
    if not fields:
        return False
    values.append(sub_category_id)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE sub_categories SET {', '.join(fields)} WHERE id = %s",
                values,
            )
            return cur.rowcount > 0


def delete(sub_category_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM sub_categories WHERE id = %s",
                (sub_category_id,),
            )
            return cur.rowcount > 0