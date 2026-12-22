"""TechNest online store (Flask). Run:  python app.py  then open http://localhost:3000
This file: setup + customer pages (C1-C5). Admin pages (A1-A5) are in admin.py."""
import os
from functools import wraps
from pathlib import Path

import bcrypt
import pymysql
from dotenv import load_dotenv
from flask import Flask, render_template, request, session, redirect, url_for, flash, abort

load_dotenv(Path(__file__).with_name('.env'))
import db          # noqa: E402  (needs the .env values)
import validate    # noqa: E402

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-change-me')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024    # uploads (product pictures) up to 2 MB
app.teardown_appcontext(db.close_db)


# ---------------------------------------------------------------- helpers
def form(*names):
    """The posted fields, trimmed (missing fields become '')."""
    return {n: request.form.get(n, '').strip() for n in names}


def login_required(role=None):
    """Page only for logged-in users (optionally only for one role)."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = session.get('user')
            if not user:
                flash('Please log in first.')
                return redirect(url_for('login'))
            if role and user['role'] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


@app.template_filter('money')
def money(n):
    return f'EGP {float(n or 0):,.2f}'


@app.template_filter('picture')
def picture(p):
    """URL of a product's picture (a placeholder when it has none)."""
    return url_for('static', filename='products/' + (p['image_file'] or 'no-image.svg'))


@app.context_processor
def cart_size():
    user = session.get('user')
    if user and user['role'] == 'customer':
        n = db.one('SELECT COALESCE(SUM(quantity), 0) AS n FROM cart_items WHERE user_id = %s', (user['user_id'],))['n']
        return {'cart_count': int(n)}
    return {'cart_count': 0}


@app.errorhandler(403)
@app.errorhandler(404)
def error_page(e):
    return render_template('error.html', message=e.description), e.code


@app.errorhandler(413)
def too_big(e):
    return render_template('error.html', message='The file is too big (2 MB at most).'), 413


# ---------------------------------------------------------------- C1: accounts
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    f = form('first_name', 'last_name', 'email', 'phone', 'new_password', 'confirm_password')
    f['email'] = f['email'].lower()
    errors = validate.account(f, new_account=True) if request.method == 'POST' else []
    if request.method == 'POST' and not errors:
        hashed = bcrypt.hashpw(f['new_password'].encode(), bcrypt.gensalt()).decode()
        try:
            db.run("INSERT INTO users (email, password_hash, first_name, last_name, phone) VALUES (%s, %s, %s, %s, %s)",
                   (f['email'], hashed, f['first_name'], f['last_name'], f['phone'] or None))
            flash('Your account was created. You can log in now.')
            return redirect(url_for('login'))
        except pymysql.MySQLError as e:
            errors.append(db.error_message(e) or 'Could not create the account.')
    return render_template('signup.html', f=f, errors=errors), 400 if errors else 200


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email, password = request.form.get('email', '').strip().lower(), request.form.get('password', '')
        user = db.one('SELECT * FROM users WHERE email = %s', (email,))
        if user and bcrypt.checkpw(password.encode(), user['password_hash'].encode()):
            session.clear()
            session['user'] = {k: user[k] for k in ('user_id', 'first_name', 'role')}
            return redirect(url_for('admin.products') if user['role'] == 'admin' else url_for('index'))
        error = 'Wrong email or password.'      # same message either way: do not reveal which emails exist
    return render_template('login.html', error=error), 401 if error else 200


@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/account', methods=['GET', 'POST'])
@login_required()
def account():
    uid = session['user']['user_id']
    user = db.one('SELECT * FROM users WHERE user_id = %s', (uid,))
    if request.method == 'GET':
        return render_template('account.html', f=user, errors=[])
    f = form('first_name', 'last_name', 'email', 'phone', 'address', 'city',
             'current_password', 'new_password', 'confirm_password')
    f['email'] = f['email'].lower()
    errors = validate.account(f, new_account=False)
    if f['new_password'] and not bcrypt.checkpw(f['current_password'].encode(), user['password_hash'].encode()):
        errors.append('Current password is wrong.')
    if not errors:
        try:
            db.run('UPDATE users SET first_name=%s, last_name=%s, email=%s, phone=%s, address=%s, city=%s WHERE user_id=%s',
                   (f['first_name'], f['last_name'], f['email'], f['phone'] or None, f['address'] or None, f['city'] or None, uid))
            if f['new_password']:
                hashed = bcrypt.hashpw(f['new_password'].encode(), bcrypt.gensalt()).decode()
                db.run('UPDATE users SET password_hash = %s WHERE user_id = %s', (hashed, uid))
            session['user'] = {**session['user'], 'first_name': f['first_name']}
            flash('Your information was updated.')
            return redirect(url_for('account'))
        except pymysql.MySQLError as e:
            errors.append(db.error_message(e) or 'Could not save your information.')
    return render_template('account.html', f=f, errors=errors), 400


# ---------------------------------------------------------------- C2: browse and search
@app.get('/')
def index():
    q, category = request.args.get('q', '').strip(), request.args.get('category', '')
    low, high, sort = request.args.get('min', ''), request.args.get('max', ''), request.args.get('sort', 'name')
    sql = ('SELECT p.*, c.name AS category FROM products p JOIN categories c USING (category_id) '
           'WHERE p.is_active')
    args = []
    if q:
        sql += ' AND (p.name LIKE %s OR p.description LIKE %s OR c.name LIKE %s)'
        args += [f'%{q}%'] * 3
    if category.isdigit():
        sql += ' AND p.category_id = %s'
        args.append(category)
    if validate.is_number(low):
        sql += ' AND p.price >= %s'
        args.append(low)
    if validate.is_number(high):
        sql += ' AND p.price <= %s'
        args.append(high)
    if request.args.get('in_stock'):
        sql += ' AND p.stock_qty > 0'
    sql += {'price_asc': ' ORDER BY p.price', 'price_desc': ' ORDER BY p.price DESC'}.get(sort, ' ORDER BY p.name')
    return render_template('index.html', products=db.query(sql, args), args=request.args,
                           categories=db.query('SELECT * FROM categories ORDER BY name'))


@app.get('/products/<int:pid>')
def product(pid):
    p = db.one('SELECT p.*, c.name AS category FROM products p JOIN categories c USING (category_id) WHERE product_id = %s', (pid,))
    if not p or (not p['is_active'] and session.get('user', {}).get('role') != 'admin'):
        abort(404, 'This product does not exist.')
    return render_template('product.html', p=p)


# ---------------------------------------------------------------- C3: cart
def load_cart(uid):
    lines = db.query('SELECT c.product_id, c.quantity, p.name, p.price, p.stock_qty, p.is_active, p.image_file, '
                     'c.quantity * p.price AS line_total '
                     'FROM cart_items c JOIN products p USING (product_id) WHERE c.user_id = %s ORDER BY p.name', (uid,))
    return lines, sum(l['line_total'] for l in lines)


@app.get('/cart')
@login_required('customer')
def cart():
    lines, subtotal = load_cart(session['user']['user_id'])
    return render_template('cart.html', lines=lines, subtotal=subtotal)


@app.post('/cart/add')
@login_required('customer')
def cart_add():
    pid, qty = request.form.get('product_id', ''), request.form.get('quantity', '1')
    if not pid.isdigit() or not qty.isdigit() or not 1 <= int(qty) <= 99:
        flash('Quantity must be a whole number between 1 and 99.')
    else:
        try:
            # already in the cart -> add to that line (the trigger checks the stock, the CHECK the 1-99 limit)
            db.run('INSERT INTO cart_items (user_id, product_id, quantity) VALUES (%s, %s, %s) '
                   'ON DUPLICATE KEY UPDATE quantity = quantity + VALUES(quantity)',
                   (session['user']['user_id'], pid, qty))
            flash('Added to your cart.')
        except pymysql.MySQLError as e:
            flash(db.error_message(e) or 'Could not add this product.')
    return redirect(request.referrer or url_for('cart'))


@app.post('/cart/update')
@login_required('customer')
def cart_update():
    pid, qty = request.form.get('product_id', ''), request.form.get('quantity', '')
    uid = session['user']['user_id']
    if not pid.isdigit() or not qty.isdigit() or int(qty) > 99:
        flash('Quantity must be a whole number between 0 and 99.')
    elif int(qty) == 0:
        db.run('DELETE FROM cart_items WHERE user_id = %s AND product_id = %s', (uid, pid))
        flash('Item removed.')
    else:
        try:
            db.run('UPDATE cart_items SET quantity = %s WHERE user_id = %s AND product_id = %s', (qty, uid, pid))
            flash('Quantity updated.')        # (an unchanged or missing line changes nothing)
        except pymysql.MySQLError as e:
            flash(db.error_message(e) or 'Could not update the quantity.')
    return redirect(url_for('cart'))


# ---------------------------------------------------------------- C4: checkout
def check_promo(code, uid, subtotal):
    """Preview of the promo rules (the checkout procedure checks them again in the database).
    Returns (discount, error)."""
    p = db.one('SELECT *, NOW() BETWEEN valid_from AND valid_to AS in_dates FROM promo_codes WHERE code = %s', (code,))
    if not p or not p['is_active'] or not p['in_dates']:
        return 0, 'This promo code is not valid.'
    if subtotal < p['min_order_amount']:
        return 0, f"This promo code needs an order of at least {money(p['min_order_amount'])}."
    used = db.one('SELECT COUNT(*) AS total, COALESCE(SUM(user_id = %s), 0) AS mine FROM orders WHERE promo_id = %s',
                  (uid, p['promo_id']))
    if (p['max_uses'] and used['total'] >= p['max_uses']) or \
       (p['max_uses_per_customer'] and used['mine'] >= p['max_uses_per_customer']):
        return 0, 'This promo code has reached its usage limit.'
    if p['discount_type'] == 'percent':
        return round(subtotal * p['discount_value'] / 100, 2), None
    return min(p['discount_value'], subtotal), None


@app.route('/checkout', methods=['GET', 'POST'])
@login_required('customer')
def checkout():
    uid = session['user']['user_id']
    lines, subtotal = load_cart(uid)
    if not lines:
        flash('Your cart is empty.')
        return redirect(url_for('cart'))
    if request.method == 'GET':
        u = db.one('SELECT address, city, phone FROM users WHERE user_id = %s', (uid,))
        f = {'ship_address': u['address'] or '', 'ship_city': u['city'] or '', 'ship_phone': u['phone'] or ''}
        return render_template('checkout.html', lines=lines, subtotal=subtotal, discount=0, f=f, errors=[])

    f = form('ship_address', 'ship_city', 'ship_phone', 'card_number', 'card_expiry', 'card_cvv', 'promo_code')
    f['promo_code'] = f['promo_code'].upper()
    discount, promo_error = check_promo(f['promo_code'], uid, subtotal) if f['promo_code'] else (0, None)
    errors = [promo_error] if promo_error else []
    if request.form.get('action') == 'pay':
        errors += validate.checkout(f)
        if not errors:
            try:
                # the whole checkout is ONE transaction inside the database (sp_place_order)
                db.run('CALL sp_place_order(%s, %s, %s, %s, %s, %s, @id)',
                       (uid, f['promo_code'] or None, f['card_number'].replace(' ', '')[-4:],
                        f['ship_address'], f['ship_city'], f['ship_phone']))
                order_id = db.one('SELECT @id AS id')['id']
                flash(f'Thank you! Order #{order_id} was placed and paid.')
                return redirect(url_for('order', oid=order_id))
            except pymysql.MySQLError as e:
                errors.append(db.error_message(e) or 'Your order could not be placed.')
    elif not promo_error and f['promo_code']:
        flash(f"Promo code {f['promo_code']} applied: you save {money(discount)}.")
    f['card_number'] = f['card_cvv'] = ''          # never send card details back to the page
    return render_template('checkout.html', lines=lines, subtotal=subtotal, discount=discount, f=f,
                           errors=errors), 400 if errors else 200


# ---------------------------------------------------------------- C5: past orders
@app.get('/orders')
@login_required('customer')
def orders():
    rows = db.query('SELECT * FROM v_order_totals WHERE user_id = %s ORDER BY order_date DESC', (session['user']['user_id'],))
    return render_template('orders.html', orders=rows)


@app.get('/orders/<int:oid>')
@login_required()
def order(oid):
    o = db.one('SELECT o.*, t.subtotal, t.total, p.code, u.first_name, u.last_name FROM orders o '
               'JOIN v_order_totals t USING (order_id) JOIN users u ON u.user_id = o.user_id '
               'LEFT JOIN promo_codes p ON p.promo_id = o.promo_id WHERE o.order_id = %s', (oid,))
    user = session['user']
    if not o or (user['role'] != 'admin' and o['user_id'] != user['user_id']):
        abort(404, 'This order does not exist.')
    items = db.query('SELECT oi.*, p.name FROM order_items oi JOIN products p USING (product_id) WHERE order_id = %s', (oid,))
    return render_template('order.html', o=o, items=items)


from admin import admin  # noqa: E402
app.register_blueprint(admin)

if __name__ == '__main__':
    # HOST=0.0.0.0 in .env lets other devices on the same Wi-Fi open the site; the default is this computer only
    app.run(host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PORT', 3000)))
