from core.db import get_conn


def get_all(business_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, telephone, address, email FROM suppliers WHERE business_id = %s ORDER BY name",
                (business_id,),
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]


def get_by_id(supplier_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, telephone, address, email, business_id FROM suppliers WHERE id = %s",
                (supplier_id,),
            )
            row = cur.fetchone()
            if row:
                cols = [d[0] for d in cur.description]
                return dict(zip(cols, row))
            return None


def get_by_name(business_id, name):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, telephone, address, email FROM suppliers WHERE business_id = %s AND LOWER(name) = LOWER(%s)",
                (business_id, cleaned),
            )
            row = cur.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))


def create(business_id, name, telephone=None, address=None, email=None):
    cleaned = (name or "").strip()
    if not cleaned:
        return None

    existing = get_by_name(business_id, cleaned)
    if existing:
        return existing

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO suppliers (business_id, name, telephone, address, email) VALUES (%s, %s, %s, %s, %s)",
                (business_id, cleaned, telephone, address, email),
            )
            return {"id": cur.lastrowid, "name": cleaned, "telephone": telephone, "address": address, "email": email}


def get_or_create(business_id, name, telephone=None, address=None, email=None):
    supplier = get_by_name(business_id, name)
    if supplier:
        return supplier
    return create(business_id, name, telephone, address, email)


def update(supplier_id, name=None, telephone=None, address=None, email=None):
    fields, values = [], []
    if name is not None:
        fields.append("name = %s")
        values.append(name.strip() if name else None)
    if telephone is not None:
        fields.append("telephone = %s")
        values.append(telephone)
    if address is not None:
        fields.append("address = %s")
        values.append(address)
    if email is not None:
        fields.append("email = %s")
        values.append(email)
    if not fields:
        return False
    values.append(supplier_id)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE suppliers SET {', '.join(fields)} WHERE id = %s",
                values,
            )
            return cur.rowcount > 0


def delete(supplier_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM suppliers WHERE id = %s",
                (supplier_id,),
            )
            return cur.rowcount > 0