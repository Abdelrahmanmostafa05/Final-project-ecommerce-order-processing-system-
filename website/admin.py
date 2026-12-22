"""Admin pages: products (A1), stock and supplier orders (A2, A3), promo codes (A4), reports (A5)."""
import uuid
from datetime import date, timedelta
from pathlib import Path

import pymysql
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, abort

import db
import validate

admin = Blueprint('admin', __name__, url_prefix='/admin')


@admin.before_request
def only_admins():
    user = session.get('user')
    if not user:
        flash('Please log in first.')
        return redirect(url_for('login'))
    if user['role'] != 'admin':
        abort(403)


def form(*names):
    return {n: request.form.get(n, '').strip() for n in names}


# ---------------------------------------------------------------- A1 + A2: products and stock
@admin.get('/')
def products():
    q = request.args.get('q', '').strip()
    rows = db.query("SELECT p.*, c.name AS category, "
                    "(SELECT quantity FROM supplier_orders s WHERE s.product_id = p.product_id AND status = 'pending' LIMIT 1) AS on_order "
                    "FROM products p JOIN categories c USING (category_id) "
                    "WHERE p.name LIKE %s OR p.sku LIKE %s ORDER BY p.is_active DESC, p.stock_qty < p.reorder_level DESC, p.name",
                    (f'%{q}%', f'%{q}%'))
    return render_template('admin_products.html', products=rows, q=q)


PICTURES = Path(__file__).with_name('static') / 'products'
# allowed picture types and the first bytes every real file of that type starts with
PICTURE_TYPES = {'png': b'\x89PNG', 'jpg': b'\xff\xd8\xff', 'jpeg': b'\xff\xd8\xff', 'webp': b'RIFF'}


def read_picture(upload):
    """(extension, bytes, error) for an uploaded picture; nothing chosen -> (None, None, None)."""
    if not upload or not upload.filename:
        return None, None, None
    ext = upload.filename.rsplit('.', 1)[-1].lower()
    data = upload.read()
    if ext not in PICTURE_TYPES or not data.startswith(PICTURE_TYPES[ext]):
        return None, None, 'The picture must be a PNG, JPG or WEBP image.'
    return ext, data, None


PRODUCT_FIELDS = ('sku', 'name', 'description', 'category_id', 'supplier_id', 'price', 'stock_qty', 'reorder_level', 'reorder_qty')


@admin.route('/products/new', methods=['GET', 'POST'])
@admin.route('/products/<int:pid>', methods=['GET', 'POST'])
def product_form(pid=None):
    p = db.one('SELECT * FROM products WHERE product_id = %s', (pid,)) if pid else None
    if pid and not p:
        abort(404, 'This product does not exist.')
    errors = []
    if request.method == 'GET':
        f = p or {'stock_qty': 0, 'reorder_level': 5, 'reorder_qty': 20, 'is_active': True}
    else:
        f = form(*PRODUCT_FIELDS)
        f['sku'] = f['sku'].upper()
        f['is_active'] = 'is_active' in request.form
        f['image_file'] = p['image_file'] if p else None
        errors = validate.product(f)
        ext, picture, picture_error = read_picture(request.files.get('image'))
        if picture_error:
            errors.append(picture_error)
        if not errors:
            new_file = f'{uuid.uuid4().hex[:16]}.{ext}' if picture else f['image_file']   # random name: never overwrites another picture
            values = [f[k] or None for k in PRODUCT_FIELDS] + [f['is_active'], new_file]
            try:
                if p:
                    db.run('UPDATE products SET sku=%s, name=%s, description=%s, category_id=%s, supplier_id=%s, price=%s, '
                           'stock_qty=%s, reorder_level=%s, reorder_qty=%s, is_active=%s, image_file=%s WHERE product_id=%s', values + [pid])
                else:
                    db.run('INSERT INTO products (sku, name, description, category_id, supplier_id, price, stock_qty, '
                           'reorder_level, reorder_qty, is_active, image_file) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', values)
                if picture:                    # saved only after the database accepted the product
                    (PICTURES / new_file).write_bytes(picture)
                flash(f"Product \"{f['name']}\" was saved.")
                return redirect(url_for('admin.products'))
            except pymysql.MySQLError as e:
                errors.append(db.error_message(e) or 'Could not save the product.')
    return render_template('admin_product_form.html', p=p, f=f, errors=errors,
                           categories=db.query('SELECT * FROM categories ORDER BY name'),
                           suppliers=db.query('SELECT * FROM suppliers ORDER BY name')), 400 if errors else 200


# ---------------------------------------------------------------- A2 + A3: supplier orders
@admin.get('/supplier-orders')
def supplier_orders():
    rows = db.query('SELECT so.*, p.name AS product, p.stock_qty, s.name AS supplier FROM supplier_orders so '
                    'JOIN products p USING (product_id) JOIN suppliers s ON s.supplier_id = so.supplier_id '
                    "ORDER BY so.status = 'pending' DESC, so.ordered_at DESC")
    products = db.query("SELECT product_id, name, reorder_qty FROM products p WHERE is_active AND NOT EXISTS "
                        "(SELECT 1 FROM supplier_orders s WHERE s.product_id = p.product_id AND status = 'pending') ORDER BY name")
    return render_template('admin_supplier_orders.html', orders=rows, products=products)


@admin.post('/supplier-orders')
def supplier_order_new():
    """A2: an admin can also reorder by hand (the trigger does it automatically)."""
    pid, qty = request.form.get('product_id', ''), request.form.get('quantity', '')
    if not pid.isdigit() or not qty.isdigit() or not 1 <= int(qty) <= 100000:
        flash('Please choose a product and a quantity between 1 and 100000.')
    else:
        try:
            # the trigger refuses a second pending order for the same product
            added = db.run('INSERT INTO supplier_orders (product_id, supplier_id, quantity) '
                           'SELECT product_id, supplier_id, %s FROM products WHERE product_id = %s AND is_active', (qty, pid))
            flash('Supplier order placed.' if added else 'This product does not exist or is retired.')
        except pymysql.MySQLError as e:
            flash(db.error_message(e) or 'Could not place the supplier order.')
    return redirect(url_for('admin.supplier_orders'))


@admin.post('/supplier-orders/<int:soid>/receive')
def supplier_order_receive(soid):
    """A3: the trigger adds the quantity to the stock."""
    try:
        changed = db.run("UPDATE supplier_orders SET status = 'received' WHERE supplier_order_id = %s", (soid,))
        flash('Arrival confirmed: the quantity was added to the stock.' if changed else 'This supplier order does not exist.')
    except pymysql.MySQLError as e:
        flash(db.error_message(e) or 'Could not confirm this order.')
    return redirect(url_for('admin.supplier_orders'))


# ---------------------------------------------------------------- A4: promo codes
@admin.get('/promos')
def promos():
    rows = db.query('SELECT p.*, (SELECT COUNT(*) FROM orders o WHERE o.promo_id = p.promo_id) AS used, '
                    'NOW() BETWEEN valid_from AND valid_to AS in_dates FROM promo_codes p ORDER BY valid_to DESC')
    return render_template('admin_promos.html', promos=rows)


PROMO_FIELDS = ('code', 'discount_type', 'discount_value', 'min_order_amount', 'max_uses', 'max_uses_per_customer',
                'valid_from', 'valid_to')


@admin.route('/promos/new', methods=['GET', 'POST'])
@admin.route('/promos/<int:promo_id>', methods=['GET', 'POST'])
def promo_form(promo_id=None):
    p = db.one('SELECT * FROM promo_codes WHERE promo_id = %s', (promo_id,)) if promo_id else None
    if promo_id and not p:
        abort(404, 'This promo code does not exist.')
    errors = []
    if request.method == 'GET':
        f = dict(p) if p else {'discount_type': 'percent', 'min_order_amount': 0, 'is_active': True,
                               'valid_from': date.today(), 'valid_to': date.today() + timedelta(days=30)}
        for k in ('valid_from', 'valid_to'):                      # format for <input type="datetime-local">
            f[k] = f[k].strftime('%Y-%m-%dT%H:%M')
    else:
        f = form(*PROMO_FIELDS)
        f['code'] = f['code'].upper()
        f['is_active'] = 'is_active' in request.form
        errors = validate.promo(f)
        if not errors:
            values = [f[k] or None for k in PROMO_FIELDS] + [f['is_active']]
            values[3] = f['min_order_amount'] or 0
            try:
                if p:
                    db.run('UPDATE promo_codes SET code=%s, discount_type=%s, discount_value=%s, min_order_amount=%s, '
                           'max_uses=%s, max_uses_per_customer=%s, valid_from=%s, valid_to=%s, is_active=%s '
                           'WHERE promo_id=%s', values + [promo_id])
                else:
                    db.run('INSERT INTO promo_codes (code, discount_type, discount_value, min_order_amount, max_uses, '
                           'max_uses_per_customer, valid_from, valid_to, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)', values)
                flash(f"Promo code {f['code']} was saved.")
                return redirect(url_for('admin.promos'))
            except pymysql.MySQLError as e:
                errors.append(db.error_message(e) or 'Could not save the promo code.')
    return render_template('admin_promo_form.html', p=p, f=f, errors=errors), 400 if errors else 200


# ---------------------------------------------------------------- A5: reports
@admin.get('/reports')
def reports():
    def day(name, default):            # a valid YYYY-MM-DD from the URL, otherwise the default
        try:
            return str(date.fromisoformat(request.args.get(name, '')))
        except ValueError:
            return str(default)
    start, end = day('from', date.today() - timedelta(days=90)), day('to', date.today())
    if end < start:
        start, end = end, start
    period = (start, end)
    in_period = 'order_date >= %s AND order_date < %s + INTERVAL 1 DAY'
    return render_template(
        'admin_reports.html', start=start, end=end,
        summary=db.one(f'SELECT COUNT(*) AS orders, COALESCE(SUM(total), 0) AS sales, '
                       f'COALESCE(SUM(discount_amount), 0) AS discounts FROM v_order_totals WHERE {in_period}', period),
        last_month=db.one("SELECT COUNT(*) AS orders, COALESCE(SUM(total), 0) AS sales FROM v_order_totals "
                          "WHERE order_date >= DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%%Y-%%m-01') "
                          "AND order_date < DATE_FORMAT(CURDATE(), '%%Y-%%m-01')"),
        customers=db.query(f'SELECT u.first_name, u.last_name, u.email, COUNT(*) AS orders, SUM(t.total) AS spent '
                           f'FROM v_order_totals t JOIN users u USING (user_id) WHERE {in_period} '
                           f'GROUP BY u.user_id ORDER BY spent DESC LIMIT 5', period),
        best=db.query(f'SELECT p.name, SUM(oi.quantity) AS units, SUM(oi.quantity * oi.unit_price) AS revenue '
                      f'FROM orders o JOIN order_items oi USING (order_id) JOIN products p USING (product_id) '
                      f'WHERE {in_period} GROUP BY p.product_id ORDER BY units DESC, revenue DESC LIMIT 10', period),
        pending=db.query("SELECT so.*, p.name AS product, s.name AS supplier FROM supplier_orders so "
                         "JOIN products p USING (product_id) JOIN suppliers s ON s.supplier_id = so.supplier_id "
                         "WHERE so.status = 'pending' ORDER BY so.ordered_at"),
        promos=db.query(f'SELECT p.code, COUNT(t.order_id) AS uses, COALESCE(SUM(t.discount_amount), 0) AS discount '
                        f'FROM promo_codes p LEFT JOIN v_order_totals t ON t.promo_id = p.promo_id AND t.{in_period} '
                        f'GROUP BY p.promo_id ORDER BY uses DESC, p.code', period))
