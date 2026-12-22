-- =====================================================================
--  E-Commerce Order Processing System - DDL (MySQL 8.0.16+)
--  1. Tables   2. View   3. Checkout procedure (transaction)   4. Triggers
--  Business-rule errors use SQLSTATE '45000' with a readable message.
-- =====================================================================
DROP DATABASE IF EXISTS ecommerce_db;
CREATE DATABASE ecommerce_db CHARACTER SET utf8mb4;
USE ecommerce_db;

-- =====================================================================
-- 1. TABLES
-- =====================================================================

-- Admins and customers share the same attributes -> one table + role.
CREATE TABLE users (
    user_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    email          VARCHAR(100)  NOT NULL,
    password_hash  CHAR(60)      NOT NULL,            -- bcrypt hash, never the password
    first_name     VARCHAR(50)   NOT NULL,
    last_name      VARCHAR(50)   NOT NULL,
    phone          VARCHAR(15)   NULL,
    address        VARCHAR(200)  NULL,                -- default shipping address
    city           VARCHAR(50)   NULL,
    role           ENUM('admin','customer') NOT NULL DEFAULT 'customer',
    CONSTRAINT pk_users        PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email  UNIQUE (email),
    CONSTRAINT chk_users_email CHECK (REGEXP_LIKE(email, '^[a-z0-9._%+-]+@[a-z0-9.-]+[.][a-z]{2,}$', 'c')),
    CONSTRAINT chk_users_hash  CHECK (password_hash LIKE '$2%'),
    CONSTRAINT chk_users_fname CHECK (CHAR_LENGTH(TRIM(first_name)) >= 2),
    CONSTRAINT chk_users_lname CHECK (CHAR_LENGTH(TRIM(last_name)) >= 2),
    CONSTRAINT chk_users_phone CHECK (phone IS NULL OR REGEXP_LIKE(phone, '^[+]?[0-9]{10,14}$'))
);

CREATE TABLE categories (
    category_id  INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name         VARCHAR(50)  NOT NULL,
    CONSTRAINT pk_categories      PRIMARY KEY (category_id),
    CONSTRAINT uq_categories_name UNIQUE (name)
);

CREATE TABLE suppliers (
    supplier_id  INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(100) NOT NULL,
    phone        VARCHAR(15)  NOT NULL,
    CONSTRAINT pk_suppliers        PRIMARY KEY (supplier_id),
    CONSTRAINT uq_suppliers_name   UNIQUE (name),
    CONSTRAINT chk_suppliers_phone CHECK (REGEXP_LIKE(phone, '^[+]?[0-9]{10,14}$'))
);

-- stock_qty < reorder_level  ->  automatic supplier order of reorder_qty units (A2).
-- Sold products cannot be deleted (orders point at them), so they are retired (is_active).
CREATE TABLE products (
    product_id     INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    sku            VARCHAR(20)   NOT NULL,
    name           VARCHAR(120)  NOT NULL,
    description    VARCHAR(1000) NULL,
    category_id    INT UNSIGNED  NOT NULL,
    supplier_id    INT UNSIGNED  NOT NULL,
    price          DECIMAL(10,2) NOT NULL,
    stock_qty      INT           NOT NULL DEFAULT 0,
    reorder_level  INT           NOT NULL DEFAULT 5,
    reorder_qty    INT           NOT NULL DEFAULT 20,
    is_active      BOOLEAN       NOT NULL DEFAULT TRUE,
    image_file     VARCHAR(60)   NULL,                -- picture in website/static/products/
    CONSTRAINT pk_products          PRIMARY KEY (product_id),
    CONSTRAINT uq_products_sku      UNIQUE (sku),
    CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories (category_id),
    CONSTRAINT fk_products_supplier FOREIGN KEY (supplier_id) REFERENCES suppliers (supplier_id),
    CONSTRAINT chk_products_sku     CHECK (REGEXP_LIKE(sku, '^[A-Z0-9-]{3,20}$', 'c')),
    CONSTRAINT chk_products_price   CHECK (price > 0),
    CONSTRAINT chk_products_image   CHECK (REGEXP_LIKE(image_file, '^[a-z0-9-]{1,50}\\.(png|jpg|jpeg|webp|svg)$', 'c')),  -- a plain file name: no folders, only picture types
    CONSTRAINT chk_products_stock   CHECK (stock_qty >= 0),        -- stock never goes negative
    CONSTRAINT chk_products_rlevel  CHECK (reorder_level >= 0),
    CONSTRAINT chk_products_rqty    CHECK (reorder_qty > 0)
);

-- One reorder of one product (A2, A3). supplier_id records who the order was
-- sent to, which stays true even if the product later changes supplier.
CREATE TABLE supplier_orders (
    supplier_order_id  INT UNSIGNED NOT NULL AUTO_INCREMENT,
    product_id         INT UNSIGNED NOT NULL,
    supplier_id        INT UNSIGNED NOT NULL,
    quantity           INT          NOT NULL,
    status             ENUM('pending','received') NOT NULL DEFAULT 'pending',
    ordered_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    received_at        DATETIME     NULL,
    CONSTRAINT pk_supplier_orders PRIMARY KEY (supplier_order_id),
    CONSTRAINT fk_so_product  FOREIGN KEY (product_id)  REFERENCES products (product_id),
    CONSTRAINT fk_so_supplier FOREIGN KEY (supplier_id) REFERENCES suppliers (supplier_id),
    CONSTRAINT chk_so_quantity CHECK (quantity > 0),
    CONSTRAINT chk_so_received CHECK ((status = 'received') = (received_at IS NOT NULL))
);

-- A4. How often a code was used is NOT stored: it is counted from orders (3NF).
CREATE TABLE promo_codes (
    promo_id              INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    code                  VARCHAR(20)   NOT NULL,
    discount_type         ENUM('percent','fixed') NOT NULL,
    discount_value        DECIMAL(10,2) NOT NULL,
    min_order_amount      DECIMAL(10,2) NOT NULL DEFAULT 0,
    max_uses              INT           NULL,          -- NULL = unlimited
    max_uses_per_customer INT           NULL,          -- NULL = unlimited
    valid_from            DATETIME      NOT NULL,
    valid_to              DATETIME      NOT NULL,
    is_active             BOOLEAN       NOT NULL DEFAULT TRUE,
    CONSTRAINT pk_promo_codes  PRIMARY KEY (promo_id),
    CONSTRAINT uq_promo_code   UNIQUE (code),
    CONSTRAINT chk_promo_code  CHECK (REGEXP_LIKE(code, '^[A-Z0-9]{4,20}$', 'c')),
    CONSTRAINT chk_promo_value CHECK (discount_value > 0),
    CONSTRAINT chk_promo_pct   CHECK (discount_type <> 'percent' OR discount_value <= 100),
    CONSTRAINT chk_promo_min   CHECK (min_order_amount >= 0),
    CONSTRAINT chk_promo_uses  CHECK (max_uses IS NULL OR max_uses > 0),
    CONSTRAINT chk_promo_upc   CHECK (max_uses_per_customer IS NULL OR max_uses_per_customer > 0),
    CONSTRAINT chk_promo_dates CHECK (valid_to > valid_from)
);

-- C3. A customer has one cart with no attributes of its own, so the cart is
-- just the M:N relationship customer-product.
CREATE TABLE cart_items (
    user_id     INT UNSIGNED NOT NULL,
    product_id  INT UNSIGNED NOT NULL,
    quantity    INT          NOT NULL,
    CONSTRAINT pk_cart_items   PRIMARY KEY (user_id, product_id),
    CONSTRAINT fk_cart_user    FOREIGN KEY (user_id)    REFERENCES users (user_id)       ON DELETE CASCADE,
    CONSTRAINT fk_cart_product FOREIGN KEY (product_id) REFERENCES products (product_id) ON DELETE CASCADE,
    CONSTRAINT chk_cart_qty    CHECK (quantity BETWEEN 1 AND 99)
);

-- C4, C5. Totals are NOT stored (view v_order_totals). discount_amount IS
-- stored because the promo may be edited later. ship_* is the address of
-- THIS order. Only the last 4 card digits are kept.
CREATE TABLE orders (
    order_id         INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id          INT UNSIGNED  NOT NULL,
    order_date       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    promo_id         INT UNSIGNED  NULL,
    discount_amount  DECIMAL(10,2) NOT NULL DEFAULT 0,
    card_last4       CHAR(4)       NOT NULL,
    ship_address     VARCHAR(200)  NOT NULL,
    ship_city        VARCHAR(50)   NOT NULL,
    ship_phone       VARCHAR(15)   NOT NULL,
    CONSTRAINT pk_orders           PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_user      FOREIGN KEY (user_id)  REFERENCES users (user_id),
    CONSTRAINT fk_orders_promo     FOREIGN KEY (promo_id) REFERENCES promo_codes (promo_id),
    CONSTRAINT chk_orders_discount CHECK (discount_amount >= 0),
    CONSTRAINT chk_orders_promo    CHECK (promo_id IS NOT NULL OR discount_amount = 0),
    CONSTRAINT chk_orders_card     CHECK (REGEXP_LIKE(card_last4, '^[0-9]{4}$')),
    CONSTRAINT chk_orders_phone    CHECK (REGEXP_LIKE(ship_phone, '^[+]?[0-9]{10,14}$'))
);

-- unit_price = price at the moment of purchase (set by a trigger).
CREATE TABLE order_items (
    order_id    INT UNSIGNED  NOT NULL,
    product_id  INT UNSIGNED  NOT NULL,
    quantity    INT           NOT NULL,
    unit_price  DECIMAL(10,2) NOT NULL,
    CONSTRAINT pk_order_items PRIMARY KEY (order_id, product_id),
    CONSTRAINT fk_oi_order    FOREIGN KEY (order_id)   REFERENCES orders (order_id),
    CONSTRAINT fk_oi_product  FOREIGN KEY (product_id) REFERENCES products (product_id),
    CONSTRAINT chk_oi_qty     CHECK (quantity > 0),
    CONSTRAINT chk_oi_price   CHECK (unit_price > 0)
);

-- =====================================================================
-- 2. VIEW: order totals, computed instead of stored
-- =====================================================================
CREATE VIEW v_order_totals AS
SELECT o.order_id, o.user_id, o.order_date, o.promo_id, o.discount_amount,
       SUM(oi.quantity)                                     AS item_count,
       SUM(oi.quantity * oi.unit_price)                     AS subtotal,
       SUM(oi.quantity * oi.unit_price) - o.discount_amount AS total
FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id;

DELIMITER $$

-- =====================================================================
-- 3. CHECKOUT (D3): the cart becomes an order in ONE transaction.
--    Any error -> ROLLBACK: no order, no stock change, cart untouched.
--    FOR UPDATE locks stop two customers from buying the last unit together.
-- =====================================================================
CREATE PROCEDURE sp_place_order(IN p_user_id INT UNSIGNED, IN p_code VARCHAR(20),
                                IN p_card_last4 CHAR(4), IN p_address VARCHAR(200),
                                IN p_city VARCHAR(50), IN p_phone VARCHAR(15),
                                OUT p_order_id INT UNSIGNED)
BEGIN
    DECLARE v_subtotal DECIMAL(10,2);
    DECLARE v_promo_id INT UNSIGNED;
    DECLARE v_type VARCHAR(10);
    DECLARE v_value, v_min, v_discount DECIMAL(10,2) DEFAULT 0;
    DECLARE v_from, v_to DATETIME;
    DECLARE v_active BOOLEAN;
    DECLARE v_max, v_max_pc, v_used, v_used_pc INT;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;                                  -- give the original error to the website
    END;

    START TRANSACTION;

    SELECT SUM(c.quantity * p.price) INTO v_subtotal
    FROM cart_items c JOIN products p ON p.product_id = c.product_id
    WHERE c.user_id = p_user_id
    FOR UPDATE;

    IF v_subtotal IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Your cart is empty.';
    END IF;

    IF p_code IS NOT NULL AND p_code <> '' THEN
        SELECT promo_id, discount_type, discount_value, min_order_amount, valid_from, valid_to,
               is_active, max_uses, max_uses_per_customer
        INTO   v_promo_id, v_type, v_value, v_min, v_from, v_to, v_active, v_max, v_max_pc
        FROM promo_codes WHERE code = p_code FOR UPDATE;

        SELECT COUNT(*), COALESCE(SUM(user_id = p_user_id), 0) INTO v_used, v_used_pc
        FROM orders WHERE promo_id = v_promo_id;

        IF v_promo_id IS NULL OR NOT v_active OR NOW() NOT BETWEEN v_from AND v_to THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This promo code is not valid.';
        ELSEIF v_subtotal < v_min THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Your order is below the minimum for this promo code.';
        ELSEIF v_used >= v_max OR v_used_pc >= v_max_pc THEN      -- NULL limit = never reached
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This promo code has reached its usage limit.';
        END IF;

        SET v_discount = IF(v_type = 'percent', ROUND(v_subtotal * v_value / 100, 2), LEAST(v_value, v_subtotal));
    END IF;

    INSERT INTO orders (user_id, promo_id, discount_amount, card_last4, ship_address, ship_city, ship_phone)
    VALUES (p_user_id, v_promo_id, v_discount, p_card_last4, p_address, p_city, p_phone);
    SET p_order_id = LAST_INSERT_ID();

    -- the triggers on order_items set the price, check the stock and reduce it
    INSERT INTO order_items (order_id, product_id, quantity, unit_price)
    SELECT p_order_id, product_id, quantity, 1 FROM cart_items WHERE user_id = p_user_id;

    DELETE FROM cart_items WHERE user_id = p_user_id;
    COMMIT;
END$$

-- =====================================================================
-- 4. TRIGGERS: rules a CHECK constraint cannot express
-- =====================================================================

-- Cart: only active products, never more than the stock.
CREATE TRIGGER trg_cart_items_bi BEFORE INSERT ON cart_items FOR EACH ROW
BEGIN
    -- a retired product counts as 0 in stock
    IF NEW.quantity > COALESCE((SELECT stock_qty FROM products WHERE product_id = NEW.product_id AND is_active), 0) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough stock for this product.';
    END IF;
END$$

CREATE TRIGGER trg_cart_items_bu BEFORE UPDATE ON cart_items FOR EACH ROW
BEGIN
    IF NEW.quantity > (SELECT stock_qty FROM products WHERE product_id = NEW.product_id) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough stock for this product.';
    END IF;
END$$

-- Only customers place orders.
CREATE TRIGGER trg_orders_bi BEFORE INSERT ON orders FOR EACH ROW
BEGIN
    IF (SELECT role FROM users WHERE user_id = NEW.user_id) <> 'customer' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only customers can place orders.';
    END IF;
END$$

-- Order line: take today's price, refuse retired products or missing stock.
CREATE TRIGGER trg_order_items_bi BEFORE INSERT ON order_items FOR EACH ROW
BEGIN
    DECLARE v_price DECIMAL(10,2);
    DECLARE v_stock INT;
    SELECT price, stock_qty INTO v_price, v_stock
    FROM products WHERE product_id = NEW.product_id AND is_active;
    IF v_price IS NULL OR NEW.quantity > v_stock THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A product in your cart is no longer available in that quantity.';
    END IF;
    SET NEW.unit_price = v_price;
END$$

-- ...then take the units out of stock.
CREATE TRIGGER trg_order_items_ai AFTER INSERT ON order_items FOR EACH ROW
    UPDATE products SET stock_qty = stock_qty - NEW.quantity WHERE product_id = NEW.product_id$$

-- A2: stock below the reorder level -> automatic supplier order
-- (when the stock goes down or the level goes up, and only if the product
-- has no pending supplier order already).
CREATE TRIGGER trg_products_ai AFTER INSERT ON products FOR EACH ROW
BEGIN
    IF NEW.is_active AND NEW.stock_qty < NEW.reorder_level THEN
        INSERT INTO supplier_orders (product_id, supplier_id, quantity)
        VALUES (NEW.product_id, NEW.supplier_id, NEW.reorder_qty);
    END IF;
END$$

CREATE TRIGGER trg_products_au AFTER UPDATE ON products FOR EACH ROW
BEGIN
    IF NEW.is_active AND NEW.stock_qty < NEW.reorder_level
       AND (NEW.stock_qty < OLD.stock_qty OR NEW.reorder_level > OLD.reorder_level)
       AND NOT EXISTS (SELECT 1 FROM supplier_orders WHERE product_id = NEW.product_id AND status = 'pending') THEN
        INSERT INTO supplier_orders (product_id, supplier_id, quantity)
        VALUES (NEW.product_id, NEW.supplier_id, NEW.reorder_qty);
    END IF;
END$$

-- A2: a new supplier order starts as pending, and a product has at most ONE pending order.
CREATE TRIGGER trg_supplier_orders_bi BEFORE INSERT ON supplier_orders FOR EACH ROW
BEGIN
    IF NEW.status <> 'pending' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A new supplier order must start as pending.';
    END IF;
    IF EXISTS (SELECT 1 FROM supplier_orders WHERE product_id = NEW.product_id AND status = 'pending') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This product already has a pending supplier order.';
    END IF;
END$$

-- A3: a received supplier order cannot change again; confirming sets the date.
CREATE TRIGGER trg_supplier_orders_bu BEFORE UPDATE ON supplier_orders FOR EACH ROW
BEGIN
    IF OLD.status = 'received' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This supplier order was already received.';
    END IF;
    IF NEW.status = 'received' THEN
        SET NEW.received_at = NOW();
    END IF;
END$$

-- ...and adds the ordered quantity to the stock.
CREATE TRIGGER trg_supplier_orders_au AFTER UPDATE ON supplier_orders FOR EACH ROW
BEGIN
    IF NEW.status = 'received' THEN
        UPDATE products SET stock_qty = stock_qty + NEW.quantity WHERE product_id = NEW.product_id;
    END IF;
END$$

DELIMITER ;
