from core.db import get_conn

STATUSES = ["free", "occupied", "reserved", "needs_cleaning"]


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, seats, zone, status, current_sale_id "
                "FROM restaurant_tables WHERE business_id=%s ORDER BY name",
                (business_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def create(business_id, name, seats=2, zone=None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO restaurant_tables (business_id, name, seats, zone) VALUES (%s,%s,%s,%s)",
                (business_id, name, seats, zone),
            )
            return cur.lastrowid


def update(table_id, name, seats, zone):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE restaurant_tables SET name=%s, seats=%s, zone=%s WHERE id=%s",
                (name, seats, zone, table_id),
            )


def set_status(table_id, status, sale_id=None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE restaurant_tables SET status=%s, current_sale_id=%s WHERE id=%s",
                (status, sale_id, table_id),
            )


def delete(table_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM restaurant_tables WHERE id=%s", (table_id,))


def transfer_order(from_table_id, to_table_id):
    """Move current_sale_id from one table to another."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_sale_id, status FROM restaurant_tables WHERE id=%s", (from_table_id,))
            row = cur.fetchone()
            if not row or not row[0]:
                return False
            sale_id = row[0]
            cur.execute(
                "UPDATE restaurant_tables SET status='occupied', current_sale_id=%s WHERE id=%s",
                (sale_id, to_table_id),
            )
            cur.execute(
                "UPDATE restaurant_tables SET status='free', current_sale_id=NULL WHERE id=%s",
                (from_table_id,),
            )
            return True
