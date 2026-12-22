"""Server-side validation. The browser checks the same rules (HTML attributes),
but anything sent to a server can be forged, so every form is checked again here.
Each function returns a list of error messages (empty = valid)."""
import re
from datetime import date, datetime

EMAIL = r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}'
PHONE = r'\+?[0-9]{10,14}'


def is_name(s):
    return 2 <= len(s) <= 50 and s[0].isalpha() and all(c.isalpha() or c in " '.-" for c in s)


def is_number(s, whole=False):
    return re.fullmatch(r'\d{1,8}' if whole else r'\d{1,8}(\.\d{1,2})?', s) is not None


def account(f, new_account):
    errors = []
    if not is_name(f['first_name']) or not is_name(f['last_name']):
        errors.append('First and last name must be 2-50 letters.')
    if len(f['email']) > 100 or not re.fullmatch(EMAIL, f['email']):
        errors.append('Please enter a valid email address.')
    if f['phone'] and not re.fullmatch(PHONE, f['phone']):
        errors.append('Phone must be 10-14 digits, optionally starting with +.')
    if new_account or f['new_password']:
        pw = f['new_password']
        if not (8 <= len(pw) <= 64 and re.search(r'[A-Za-z]', pw) and re.search(r'\d', pw)):
            errors.append('Password must be 8-64 characters with at least one letter and one digit.')
        elif pw != f['confirm_password']:
            errors.append('Passwords do not match.')
    return errors


def product(f):
    errors = []
    if not re.fullmatch(r'[A-Z0-9-]{3,20}', f['sku']):
        errors.append('SKU must be 3-20 capital letters, digits or dashes.')
    if not 2 <= len(f['name']) <= 120:
        errors.append('Name must be 2-120 characters.')
    if len(f['description']) > 1000:
        errors.append('Description must be at most 1000 characters.')
    if not f['category_id'].isdigit() or not f['supplier_id'].isdigit():
        errors.append('Please choose a category and a supplier.')
    if not is_number(f['price']) or float(f['price']) <= 0:
        errors.append('Price must be a number greater than 0.')
    if not all(is_number(f[k], whole=True) for k in ('stock_qty', 'reorder_level', 'reorder_qty')):
        errors.append('Stock, reorder level and reorder quantity must be whole numbers.')
    elif int(f['reorder_qty']) < 1:
        errors.append('Reorder quantity must be at least 1.')
    return errors


def promo(f):
    errors = []
    if not re.fullmatch(r'[A-Z0-9]{4,20}', f['code']):
        errors.append('Code must be 4-20 capital letters or digits.')
    if f['discount_type'] not in ('percent', 'fixed'):
        errors.append('Please choose a discount type.')
    if not is_number(f['discount_value']) or float(f['discount_value']) <= 0:
        errors.append('Discount must be a number greater than 0.')
    elif f['discount_type'] == 'percent' and float(f['discount_value']) > 100:
        errors.append('A percentage discount cannot be more than 100.')
    if f['min_order_amount'] and not is_number(f['min_order_amount']):
        errors.append('Minimum order must be a number.')
    for k in ('max_uses', 'max_uses_per_customer'):
        if f[k] and (not is_number(f[k], whole=True) or int(f[k]) < 1):
            errors.append('Usage limits must be whole numbers of at least 1 (or empty for unlimited).')
            break
    try:
        if datetime.fromisoformat(f['valid_to']) <= datetime.fromisoformat(f['valid_from']):
            errors.append('"Valid to" must be after "valid from".')
    except ValueError:
        errors.append('Please enter valid "valid from" and "valid to" dates.')
    return errors


def luhn(digits):
    """Standard checksum every real card number passes."""
    total = 0
    for i, d in enumerate(int(c) for c in reversed(digits)):
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def checkout(f):
    errors = []
    if len(f['ship_address']) < 5 or len(f['ship_city']) < 2:
        errors.append('Please enter the full shipping address and city.')
    if not re.fullmatch(PHONE, f['ship_phone']):
        errors.append('Phone must be 10-14 digits, optionally starting with +.')
    card = f['card_number'].replace(' ', '')
    if not re.fullmatch(r'\d{13,19}', card) or not luhn(card):
        errors.append('This card number is not valid.')
    m = re.fullmatch(r'(0[1-9]|1[0-2])/(\d\d)', f['card_expiry'])
    if not m:
        errors.append('Expiry must be MM/YY.')
    elif (2000 + int(m.group(2)), int(m.group(1))) < (date.today().year, date.today().month):
        errors.append('This card has expired.')
    if not re.fullmatch(r'\d{3,4}', f['card_cvv']):
        errors.append('CVV must be 3 or 4 digits.')
    return errors
