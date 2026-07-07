from datetime import datetime, timedelta
from core.db import get_conn


def _date_range(period, start_dt=None, end_dt=None):
    today = datetime.now().date()
    if period == "today":
        return str(today), str(today + timedelta(days=1))
    if period == "week":
        week_start = today - timedelta(days=today.weekday())
        return str(week_start), None
    if period == "shift":
        from core.app_settings import get_day_started_at
        return None, None  # handled by caller
    if period == "custom":
        return str(start_dt) if start_dt else None, str(end_dt) if end_dt else None
    return str(today), str(today + timedelta(days=1))


def sales_by_category(business_id, period="today", shift_start=None, start_dt=None, end_dt=None):
    """Returns list of {category, total_qty, total_revenue}."""
    s, e = _date_range(period, start_dt, end_dt)
    if period == "shift":
        s = str(shift_start) if shift_start else None
        e = None

    with get_conn() as conn:
        with conn.cursor() as cur:
            base = """
                SELECT
                    COALESCE(rc.name, 'Uncategorized') AS category,
                    COALESCE(SUM(roi.quantity), 0)     AS total_qty,
                    COALESCE(SUM(roi.subtotal), 0)     AS total_revenue
                FROM restaurant_order_items roi
                JOIN restaurant_orders ro ON ro.id = roi.order_id
                LEFT JOIN restaurant_categories rc ON rc.id = roi.category_id
                WHERE ro.business_id = %s AND ro.status = 'closed'
            """
            params = [business_id]
            if s:
                base += " AND ro.closed_at >= %s"
                params.append(s)
            if e:
                base += " AND ro.closed_at < %s"
                params.append(e)
            base += " GROUP BY COALESCE(rc.name,'Uncategorized') ORDER BY total_qty DESC"
            cur.execute(base, params)
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def sales_by_product(business_id, period="today", shift_start=None, start_dt=None, end_dt=None):
    """Returns list of {product_name, category, total_qty, total_revenue}."""
    s, e = _date_range(period, start_dt, end_dt)
    if period == "shift":
        s = str(shift_start) if shift_start else None
        e = None

    with get_conn() as conn:
        with conn.cursor() as cur:
            base = """
                SELECT
                    roi.name                                AS product_name,
                    COALESCE(rc.name, 'Uncategorized')     AS category,
                    COALESCE(SUM(roi.quantity), 0)         AS total_qty,
                    COALESCE(SUM(roi.subtotal), 0)         AS total_revenue
                FROM restaurant_order_items roi
                JOIN restaurant_orders ro ON ro.id = roi.order_id
                LEFT JOIN restaurant_categories rc ON rc.id = roi.category_id
                WHERE ro.business_id = %s AND ro.status = 'closed'
            """
            params = [business_id]
            if s:
                base += " AND ro.closed_at >= %s"
                params.append(s)
            if e:
                base += " AND ro.closed_at < %s"
                params.append(e)
            base += " GROUP BY roi.name, COALESCE(rc.name,'Uncategorized') ORDER BY total_qty DESC"
            cur.execute(base, params)
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


def best_sellers(business_id, period="today", limit=5, shift_start=None, start_dt=None, end_dt=None):
    rows = sales_by_product(business_id, period, shift_start, start_dt, end_dt)
    return rows[:limit]


def summary(business_id, period="today", shift_start=None, start_dt=None, end_dt=None):
    s, e = _date_range(period, start_dt, end_dt)
    if period == "shift":
        s = str(shift_start) if shift_start else None
        e = None

    with get_conn() as conn:
        with conn.cursor() as cur:
            base = """
                SELECT
                    COUNT(DISTINCT ro.id)          AS order_count,
                    COALESCE(SUM(roi.quantity), 0) AS total_items,
                    COALESCE(SUM(roi.subtotal), 0) AS total_revenue
                FROM restaurant_orders ro
                LEFT JOIN restaurant_order_items roi ON roi.order_id = ro.id
                WHERE ro.business_id = %s AND ro.status = 'closed'
            """
            params = [business_id]
            if s:
                base += " AND ro.closed_at >= %s"
                params.append(s)
            if e:
                base += " AND ro.closed_at < %s"
                params.append(e)
            cur.execute(base, params)
            cols = [d[0] for d in cur.description]
            row = cur.fetchone()
            return dict(zip(cols, row)) if row else {}
