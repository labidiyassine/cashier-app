from core.db import get_conn, is_sqlite
from datetime import datetime, timedelta

def create(sale_data):
    with get_conn() as conn:
        with conn.cursor() as cur:
            if is_sqlite():
                cur.execute("""
                    INSERT INTO sales
                        (business_id, cashier_id, total, tax, discount,
                         payment_method, cash_given, change_due)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    sale_data["business_id"],
                    sale_data["cashier_id"],
                    sale_data["total"],
                    sale_data.get("tax", 0),
                    sale_data.get("discount", 0),
                    sale_data.get("payment_method", "cash"),
                    sale_data.get("cash_given"),
                    sale_data.get("change_due"),
                ))
                sale_id = cur.lastrowid
            else:
                cur.execute("""
                    INSERT INTO sales
                        (business_id, cashier_id, total, tax, discount,
                         payment_method, cash_given, change_due)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    sale_data["business_id"],
                    sale_data["cashier_id"],
                    sale_data["total"],
                    sale_data.get("tax", 0),
                    sale_data.get("discount", 0),
                    sale_data.get("payment_method", "cash"),
                    sale_data.get("cash_given"),
                    sale_data.get("change_due"),
                ))
                sale_id = cur.fetchone()[0]

            for item in sale_data["items"]:
                cur.execute("""
                    INSERT INTO sale_items
                        (sale_id, product_id, name, quantity, unit_price, subtotal)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    sale_id,
                    item["product_id"],
                    item["name"],
                    item["quantity"],
                    item["unit_price"],
                    item["subtotal"],
                ))
                cur.execute(
                    "UPDATE products SET stock = stock - %s WHERE id = %s",
                    (item["quantity"], item["product_id"]),
                )
    return sale_id

def get_recent(business_id, limit=20):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.id, s.total, s.payment_method, s.created_at,
                       u.name AS cashier_name
                FROM sales s
                JOIN users u ON u.id = s.cashier_id
                WHERE s.business_id = %s
                ORDER BY s.created_at DESC
                LIMIT %s
            """, (business_id, limit))
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_id(business_id, sale_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.id, s.business_id, s.cashier_id, s.total, s.tax, s.discount,
                       s.payment_method, s.cash_given, s.change_due, s.created_at,
                       u.name AS cashier_name
                FROM sales s
                JOIN users u ON u.id = s.cashier_id
                WHERE s.business_id = %s AND s.id = %s
            """, (business_id, sale_id))
            row = cur.fetchone()
            if not row:
                return None

            cols = [d[0] for d in cur.description]
            sale = dict(zip(cols, row))

            cur.execute("""
                SELECT id, product_id, name, quantity, unit_price, subtotal
                FROM sale_items
                WHERE sale_id = %s
                ORDER BY id
            """, (sale_id,))
            item_cols = [d[0] for d in cur.description]
            sale["items"] = [dict(zip(item_cols, item)) for item in cur.fetchall()]
            return sale

def get_daily_summary(business_id):
    start = datetime.now().date()
    end = start + timedelta(days=1)
    return get_summary_between(business_id, start, end)


def get_weekly_summary(business_id):
    start = datetime.now().date()
    week_start = start - timedelta(days=start.weekday())
    return get_summary_between(business_id, week_start, None)


def get_monthly_summary(business_id):
    start = datetime.now().date()
    month_start = start.replace(day=1)
    return get_summary_between(business_id, month_start, None)


def get_summary_between(business_id, start_dt, end_dt=None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            if end_dt is None:
                cur.execute("""
                    SELECT
                        COUNT(*)                 AS sale_count,
                        COALESCE(SUM(total), 0)  AS revenue,
                        COALESCE(AVG(total), 0)  AS avg_basket,
                        COALESCE(SUM(tax), 0)    AS total_tax
                    FROM sales
                    WHERE business_id = %s
                      AND created_at >= %s
                """, (business_id, start_dt))
            else:
                cur.execute("""
                    SELECT
                        COUNT(*)                 AS sale_count,
                        COALESCE(SUM(total), 0)  AS revenue,
                        COALESCE(AVG(total), 0)  AS avg_basket,
                        COALESCE(SUM(tax), 0)    AS total_tax
                    FROM sales
                    WHERE business_id = %s
                      AND created_at >= %s
                      AND created_at < %s
                """, (business_id, start_dt, end_dt))
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, cur.fetchone()))