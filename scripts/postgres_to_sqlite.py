import sqlite3
import psycopg2
import os
import sys
# ensure project root is on sys.path so `config` can be imported when run as a script
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config.settings import DB_CONFIG

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'posapp.db')

def _normalize_value(v):
    import decimal, datetime
    if v is None:
        return None
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (datetime.date, datetime.datetime, datetime.time)):
        return v.isoformat(sep=' ') if hasattr(v, 'isoformat') else str(v)
    return v


def copy_table(pg_cur, sqlite_cur, table, cols):
    pg_cur.execute(f"SELECT {', '.join(cols)} FROM {table}")
    rows = pg_cur.fetchall()
    if not rows:
        return
    placeholders = ','.join(['?'] * len(cols))
    norm_rows = []
    for r in rows:
        norm_rows.append([_normalize_value(x) for x in r])
    sqlite_cur.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})", norm_rows)


def main():
    print('Connecting to Postgres...')
    pg = psycopg2.connect(host=DB_CONFIG['host'], port=DB_CONFIG['port'], database=DB_CONFIG['database'], user=DB_CONFIG['user'], password=DB_CONFIG['password'])
    pg_cur = pg.cursor()

    print('Opening sqlite template...')
    if not os.path.exists(OUT):
        raise SystemExit('Template sqlite DB not found at ' + OUT)
    # Work on a temp file to avoid corrupting template
    tmp = OUT + '.tmp'
    if os.path.exists(tmp):
        os.remove(tmp)
    import shutil
    shutil.copyfile(OUT, tmp)

    sq = sqlite3.connect(tmp)
    sq_cur = sq.cursor()

    print('Clearing target tables...')
    # delete existing content to replace with postgres data
    for t in ['sale_items','sales','products','categories','users','businesses','app_settings']:
        try:
            sq_cur.execute(f'DELETE FROM {t}')
        except Exception as e:
            print('Skipping delete for', t, e)

    print('Copying businesses...')
    copy_table(pg_cur, sq_cur, 'businesses', ['id','name','module','active','created_at'])
    print('Copying users...')
    copy_table(pg_cur, sq_cur, 'users', ['id','name','pin','role','active','created_at'])
    print('Copying categories...')
    copy_table(pg_cur, sq_cur, 'categories', ['id','business_id','name','created_at'])
    print('Copying products...')
    copy_table(pg_cur, sq_cur, 'products', ['id','business_id','category_id','name','barcode','price','stock','unit','active','image_path','created_at'])
    print('Copying sales...')
    copy_table(pg_cur, sq_cur, 'sales', ['id','business_id','cashier_id','total','tax','discount','payment_method','cash_given','change_due','created_at'])
    print('Copying sale_items...')
    copy_table(pg_cur, sq_cur, 'sale_items', ['id','sale_id','product_id','name','quantity','unit_price','subtotal'])
    print('Copying app_settings...')
    try:
        copy_table(pg_cur, sq_cur, 'app_settings', ['business_id','language','logo_path','day_started_at','updated_at'])
    except Exception as e:
        print('app_settings table missing or copy failed:', e)

    sq.commit()
    sq.close()
    pg.close()

    # overwrite original template with converted tmp
    shutil.copyfile(tmp, OUT)
    os.remove(tmp)
    print('Wrote populated sqlite DB to', OUT)

if __name__ == '__main__':
    main()
