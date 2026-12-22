"""MySQL connection (one per request) and readable database error messages."""
import os
import re
import pymysql
from flask import g


def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(host=os.getenv('DB_HOST', 'localhost'), port=int(os.getenv('DB_PORT', 3306)),
                               user=os.getenv('DB_USER', 'root'), password=os.getenv('DB_PASSWORD', ''),
                               database=os.getenv('DB_NAME', 'ecommerce_db'), autocommit=True,
                               cursorclass=pymysql.cursors.DictCursor)
    return g.db


def close_db(_error=None):
    db = g.pop('db', None)
    if db:
        db.close()


def query(sql, args=()):
    """Runs SQL and returns all rows as dicts. (A literal % in SQL is written %%.)"""
    with get_db().cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def one(sql, args=()):
    rows = query(sql, args)
    return rows[0] if rows else None


def run(sql, args=()):
    """Runs INSERT / UPDATE / DELETE / CALL and returns how many rows it changed."""
    with get_db().cursor() as cur:
        return cur.execute(sql, args)


# The database is the last line of defence. If something gets past the website's
# own checks, MySQL refuses it and the user sees one of these messages.
UNIQUE_MESSAGES = {
    'uq_users_email': 'An account with this email already exists.',
    'uq_products_sku': 'Another product already uses this SKU.',
    'uq_promo_code': 'A promo code with this code already exists.',
}


def error_message(e):
    """Turns a MySQL error into a sentence for the user (None = unexpected error)."""
    code, text = e.args[0], str(e.args[1])
    if code == 1644:                      # SIGNAL from a trigger / procedure: already readable
        return text
    if code == 1062:                      # UNIQUE violated
        key = re.search(r"key '(?:\w+\.)?(\w+)'", text)
        return UNIQUE_MESSAGES.get(key.group(1) if key else '', 'This value already exists.')
    if code == 3819:                      # CHECK constraint violated
        name = re.search(r"'(\w+)'", text)
        return f"The database refused an invalid value (rule {name.group(1) if name else 'CHECK'})."
    if code in (1451, 1452):              # FOREIGN KEY violated
        return 'This record is linked to other data.'
    return None
