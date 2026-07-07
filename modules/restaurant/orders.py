from core.db import get_conn, is_sqlite


def get_open_order(table_id):
    """Return the open order for a table, or None."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, business_id, table_id, cashier_id, status, created_at "
                "FROM restaurant_orders WHERE table_id=%s AND status='open' "
                "ORDER BY created_at DESC LIMIT 1",
                (table_id,),
            )
            row = cur.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def open_order(business_id, table_id, cashier_id):
    """Open a new order for a table. Returns order_id."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            if is_sqlite():
                cur.execute(
                    "INSERT INTO restaurant_orders (business_id, table_id, cashier_id, status) "
                    "VALUES (%s, %s, %s, 'open')",
                    (business_id, table_id, cashier_id),
                )
                order_id = cur.lastrowid
            else:
                cur.execute(
                    "INSERT INTO restaurant_orders (business_id, table_id, cashier_id, status) "
                    "VALUES (%s, %s, %s, 'open') RETURNING id",
                    (business_id, table_id, cashier_id),
                )
                order_id = cur.fetchone()[0]
    return order_id


def get_order_items(order_id):
    """Return all items for an order."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, product_id, name, category_id, quantity, unit_price, subtotal "
                "FROM restaurant_order_items WHERE order_id=%s ORDER BY id",
                (order_id,),
            )
            cols = [d[0] for d in cur.description]
            items = [dict(zip(cols, r)) for r in cur.fetchall()]
            # Normalize numeric types (Postgres returns Decimal, SQLite returns float)
            for item in items:
                item["quantity"] = float(item["quantity"])
                item["unit_price"] = float(item["unit_price"])
                item["subtotal"] = float(item["subtotal"])
            return items


def add_item(order_id, product_id, name, quantity, unit_price, category_id=None):
    """Add or increment an item in the order. Returns item_id."""
    quantity = float(quantity)
    unit_price = float(unit_price)
    subtotal = round(quantity * unit_price, 3)
    with get_conn() as conn:
        with conn.cursor() as cur:
            # Check if same product already in order
            cur.execute(
                "SELECT id, quantity FROM restaurant_order_items "
                "WHERE order_id=%s AND product_id=%s",
                (order_id, product_id),
            )
            existing = cur.fetchone()
            if existing:
                existing_qty = float(existing[1])
                new_qty = existing_qty + quantity
                new_sub = round(new_qty * unit_price, 3)
                cur.execute(
                    "UPDATE restaurant_order_items SET quantity=%s, subtotal=%s WHERE id=%s",
                    (new_qty, new_sub, existing[0]),
                )
                return existing[0]
            if is_sqlite():
                cur.execute(
                    "INSERT INTO restaurant_order_items "
                    "(order_id, product_id, name, category_id, quantity, unit_price, subtotal) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (order_id, product_id, name, category_id, quantity, unit_price, subtotal),
                )
                return cur.lastrowid
            else:
                cur.execute(
                    "INSERT INTO restaurant_order_items "
                    "(order_id, product_id, name, category_id, quantity, unit_price, subtotal) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (order_id, product_id, name, category_id, quantity, unit_price, subtotal),
                )
                return cur.fetchone()[0]


def update_item_qty(item_id, quantity, unit_price):
    quantity = float(quantity)
    unit_price = float(unit_price)
    subtotal = round(quantity * unit_price, 3)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE restaurant_order_items SET quantity=%s, subtotal=%s WHERE id=%s",
                (quantity, subtotal, item_id),
            )


def remove_item(item_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM restaurant_order_items WHERE id=%s", (item_id,))


def close_order(order_id):
    """Mark order as closed (after payment)."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            if is_sqlite():
                cur.execute(
                    "UPDATE restaurant_orders SET status='closed', closed_at=CURRENT_TIMESTAMP "
                    "WHERE id=%s",
                    (order_id,),
                )
            else:
                cur.execute(
                    "UPDATE restaurant_orders SET status='closed', closed_at=NOW() WHERE id=%s",
                    (order_id,),
                )


def get_order_total(order_id):
    """Return (subtotal, items_list) for an order."""
    items = get_order_items(order_id)
    subtotal = round(sum(float(i["subtotal"]) for i in items), 3)
    return subtotal, items