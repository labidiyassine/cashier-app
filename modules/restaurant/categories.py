from core.db import get_conn


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, sort_order FROM restaurant_categories "
                "WHERE business_id = %s ORDER BY sort_order, name",
                (business_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def create(business_id, name):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COALESCE(MAX(sort_order),0)+1 FROM restaurant_categories WHERE business_id=%s",
                (business_id,),
            )
            order = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO restaurant_categories (business_id, name, sort_order) VALUES (%s,%s,%s)",
                (business_id, name, order),
            )
            return cur.lastrowid


def update(cat_id, name):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE restaurant_categories SET name=%s WHERE id=%s", (name, cat_id))


def delete(cat_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM restaurant_categories WHERE id=%s", (cat_id,))


def reorder(cat_id, new_order):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE restaurant_categories SET sort_order=%s WHERE id=%s", (new_order, cat_id))
