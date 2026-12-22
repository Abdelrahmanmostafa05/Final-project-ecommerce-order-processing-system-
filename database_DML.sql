-- =====================================================================
--  Sample data. Dates are relative to NOW() so the reports always have
--  recent data. Passwords: admin = Body_2005#, customers = Customer@123
-- =====================================================================
USE ecommerce_db;

INSERT INTO categories (category_id, name) VALUES
(1, 'Laptops'), (2, 'Smartphones'), (3, 'Audio'), (4, 'Accessories');

INSERT INTO suppliers (supplier_id, name, email, phone) VALUES
(1, 'Delta Computers',    'orders@deltacomputers.com', '0223456789'),
(2, 'Nile Mobile Trading','sales@nilemobile.com',      '0224567890'),
(3, 'SoundWave Egypt',    'supply@soundwave.com.eg',   '0225678901');

INSERT INTO users (user_id, email, password_hash, first_name, last_name, phone, address, city, role) VALUES
(1, 'bodymshawky2005@gmail.com', '$2b$10$gwzx.LjF2xBKsfQRKxlbj.rqpczFZn1Pr0VfAfn2fkKfKQtevSqrK', 'Body', 'Shawky', '01000000001', NULL, NULL, 'admin'),
(2, 'ahmed.hassan@gmail.com', '$2b$10$XspOB7JM5Mu4OtYYrrGKIOcVN/yAdfWJTG.u5M27zXgqOlNTwpx1S', 'Ahmed', 'Hassan', '01012345671', '12 El Horreya Rd, Sporting', 'Alexandria', 'customer'),
(3, 'sara.ali@gmail.com',     '$2b$10$XspOB7JM5Mu4OtYYrrGKIOcVN/yAdfWJTG.u5M27zXgqOlNTwpx1S', 'Sara', 'Ali', '01112345672', '5 Tahrir St, Dokki', 'Giza', 'customer'),
(4, 'omar.khaled@yahoo.com',  '$2b$10$XspOB7JM5Mu4OtYYrrGKIOcVN/yAdfWJTG.u5M27zXgqOlNTwpx1S', 'Omar', 'Khaled', '01212345673', '30 Abbas El Akkad, Nasr City', 'Cairo', 'customer'),
(5, 'nour.mostafa@gmail.com', '$2b$10$XspOB7JM5Mu4OtYYrrGKIOcVN/yAdfWJTG.u5M27zXgqOlNTwpx1S', 'Nour', 'Mostafa', '01512345674', '8 Port Said St', 'Mansoura', 'customer'),
(6, 'youssef.ibrahim@outlook.com', '$2b$10$XspOB7JM5Mu4OtYYrrGKIOcVN/yAdfWJTG.u5M27zXgqOlNTwpx1S', 'Youssef', 'Ibrahim', '01012345675', '21 Gamal Abdel Nasser St', 'Tanta', 'customer');

-- stock is chosen so that, after the orders below, products 1, 3 and 9 fall
-- below their reorder level and the trigger places supplier orders for them.
INSERT INTO products (product_id, sku, name, description, category_id, supplier_id, price, stock_qty, reorder_level, reorder_qty, image_file) VALUES
(1,  'LAP-DELL-15',    'Dell Inspiron 15',               'Intel Core i5, 8GB RAM, 512GB SSD, 15.6" Full HD.', 1, 1, 32999.00, 4,  3, 10, 'lap-dell-15.svg'),
(2,  'LAP-LEN-IP5',    'Lenovo IdeaPad 5',               'AMD Ryzen 7, 16GB RAM, 512GB SSD, 14" display.',  1, 1, 27499.00, 6,  3, 10, 'lap-len-ip5.svg'),
(3,  'LAP-HP-PAV14',   'HP Pavilion 14',                 'Intel Core i5, 8GB RAM, 256GB SSD, 14" display.', 1, 1, 24999.00, 3,  3, 10, 'lap-hp-pav14.svg'),
(4,  'PHN-SAM-A55',    'Samsung Galaxy A55',             '8GB RAM, 256GB, 50MP camera, 5000mAh battery.',   2, 2, 17999.00, 15, 5, 20, 'phn-sam-a55.svg'),
(5,  'PHN-IPH-15',     'iPhone 15 128GB',                'A16 Bionic chip, 48MP camera, USB-C.',            2, 2, 49999.00, 6,  3, 10, 'phn-iph-15.svg'),
(6,  'PHN-XIA-RN13',   'Xiaomi Redmi Note 13',           '8GB RAM, 256GB, AMOLED 120Hz display.',           2, 2, 9999.00,  20, 5, 20, 'phn-xia-rn13.svg'),
(7,  'AUD-SONY-XM5',   'Sony WH-1000XM5 Headphones',     'Wireless noise-cancelling headphones, 30h battery.', 3, 3, 16499.00, 9, 3, 10, 'aud-sony-xm5.svg'),
(8,  'AUD-JBL-FLIP6',  'JBL Flip 6 Bluetooth Speaker',   'Portable waterproof speaker, 12h playtime.',      3, 3, 5299.00,  12, 4, 15, 'aud-jbl-flip6.svg'),
(9,  'AUD-APL-AP2',    'Apple AirPods Pro 2',            'Active noise cancellation, USB-C case.',          3, 3, 11999.00, 4,  3, 10, 'aud-apl-ap2.svg'),
(10, 'ACC-ANK-PB20',   'Anker PowerCore 20000mAh',       'Power bank with two USB ports, 20W fast charging.', 4, 3, 1899.00, 25, 8, 30, 'acc-ank-pb20.svg'),
(11, 'ACC-SAN-USB128', 'SanDisk Ultra 128GB USB Flash',  'USB 3.0 flash drive, up to 130MB/s.',             4, 3, 499.00,   40, 10, 50, 'acc-san-usb128.svg'),
(12, 'ACC-LOG-M185',   'Logitech M185 Wireless Mouse',   'Compact wireless mouse, 12-month battery life.',  4, 1, 449.00,   30, 10, 40, 'acc-log-m185.svg'),
(13, 'ACC-OLD-MUSB',   'Micro-USB Cable 1m',             'Old cable model, no longer sold.',                4, 3, 99.00,    10, 5, 20, 'acc-old-musb.svg');

-- Past supplier orders that already arrived (A3 adds them to the stock).
INSERT INTO supplier_orders (supplier_order_id, product_id, supplier_id, quantity, ordered_at) VALUES
(1, 10, 3, 30, NOW() - INTERVAL 60 DAY),
(2, 4,  2, 20, NOW() - INTERVAL 40 DAY);
UPDATE supplier_orders SET status = 'received' WHERE supplier_order_id IN (1, 2);

INSERT INTO promo_codes (promo_id, code, discount_type, discount_value, min_order_amount, max_uses, max_uses_per_customer, valid_from, valid_to, is_active) VALUES
(1, 'WELCOME10', 'percent', 10,  0,    NULL, 1,    NOW() - INTERVAL 90 DAY,  NOW() + INTERVAL 270 DAY, TRUE),   -- once per customer
(2, 'SAVE500',   'fixed',   500, 5000, NULL, 3,    NOW() - INTERVAL 40 DAY,  NOW() + INTERVAL 60 DAY,  TRUE),
(3, 'FLASH20',   'percent', 20,  0,    2,    NULL, NOW() - INTERVAL 20 DAY,  NOW() + INTERVAL 10 DAY,  TRUE),   -- used up
(4, 'SUMMER15',  'percent', 15,  0,    NULL, NULL, NOW() - INTERVAL 150 DAY, NOW() - INTERVAL 60 DAY,  TRUE),   -- expired
(5, 'NEWYEAR25', 'percent', 25,  0,    NULL, 1,    NOW() + INTERVAL 20 DAY,  NOW() + INTERVAL 50 DAY,  TRUE),   -- not started
(6, 'OLDCODE5',  'fixed',   50,  0,    NULL, NULL, NOW() - INTERVAL 30 DAY,  NOW() + INTERVAL 30 DAY,  FALSE);  -- disabled

-- Past orders. discount_amount is what the promo gave at that time.
-- unit_price is set by the trigger (the 1 is a placeholder) and the stock is reduced.
INSERT INTO orders (order_id, user_id, order_date, promo_id, discount_amount, card_last4, ship_address, ship_city, ship_phone) VALUES
(1,  2, NOW() - INTERVAL 115 DAY, 4,    4949.85, '4242', '12 El Horreya Rd, Sporting', 'Alexandria', '01012345671'),
(2,  3, NOW() - INTERVAL 100 DAY, NULL, 0,       '1111', '5 Tahrir St, Dokki',         'Giza',       '01112345672'),
(3,  4, NOW() - INTERVAL 92 DAY,  NULL, 0,       '4444', '30 Abbas El Akkad, Nasr City', 'Cairo',    '01212345673'),
(4,  5, NOW() - INTERVAL 80 DAY,  NULL, 0,       '5555', '8 Port Said St',             'Mansoura',   '01512345674'),
(5,  2, NOW() - INTERVAL 70 DAY,  NULL, 0,       '4242', '12 El Horreya Rd, Sporting', 'Alexandria', '01012345671'),
(6,  6, NOW() - INTERVAL 55 DAY,  1,    2749.90, '6666', '21 Gamal Abdel Nasser St',   'Tanta',      '01012345675'),
(7,  3, NOW() - INTERVAL 45 DAY,  1,    1999.80, '1111', '5 Tahrir St, Dokki',         'Giza',       '01112345672'),
(8,  4, NOW() - INTERVAL 38 DAY,  NULL, 0,       '4444', '30 Abbas El Akkad, Nasr City', 'Cairo',    '01212345673'),
(9,  5, NOW() - INTERVAL 33 DAY,  2,    500.00,  '5555', '8 Port Said St',             'Mansoura',   '01512345674'),
(10, 6, NOW() - INTERVAL 25 DAY,  NULL, 0,       '6666', '21 Gamal Abdel Nasser St',   'Tanta',      '01012345675'),
(11, 2, NOW() - INTERVAL 18 DAY,  3,    2399.80, '4242', '12 El Horreya Rd, Sporting', 'Alexandria', '01012345671'),
(12, 4, NOW() - INTERVAL 15 DAY,  3,    759.60,  '4444', '30 Abbas El Akkad, Nasr City', 'Cairo',    '01212345673'),
(13, 3, NOW() - INTERVAL 10 DAY,  NULL, 0,       '1111', '5 Tahrir St, Dokki',         'Giza',       '01112345672'),
(14, 5, NOW() - INTERVAL 6 DAY,   NULL, 0,       '5555', '8 Port Said St',             'Mansoura',   '01512345674'),
(15, 6, NOW() - INTERVAL 3 DAY,   2,    500.00,  '6666', '21 Gamal Abdel Nasser St',   'Tanta',      '01012345675'),
(16, 2, NOW() - INTERVAL 1 DAY,   NULL, 0,       '4242', '12 El Horreya Rd, Sporting', 'Alexandria', '01012345671');

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
(1, 1, 1, 1),
(2, 4, 1, 1), (2, 11, 2, 1),
(3, 7, 1, 1),
(4, 5, 1, 1), (4, 9, 1, 1),
(5, 8, 2, 1), (5, 10, 1, 1),
(6, 2, 1, 1),
(7, 6, 2, 1),
(8, 1, 1, 1), (8, 12, 1, 1),
(9, 7, 1, 1),
(10, 13, 3, 1), (10, 11, 1, 1),
(11, 9, 1, 1),
(12, 10, 2, 1),
(13, 3, 1, 1),
(14, 4, 1, 1), (14, 12, 2, 1),
(15, 5, 1, 1),
(16, 8, 1, 1), (16, 11, 3, 1);

-- The old cable was sold, so it cannot be deleted: it is retired instead.
UPDATE products SET is_active = FALSE WHERE product_id = 13;

-- An admin also placed one supplier order by hand.
INSERT INTO supplier_orders (product_id, supplier_id, quantity) VALUES (7, 3, 5);

-- Items waiting in carts.
INSERT INTO cart_items (user_id, product_id, quantity) VALUES
(2, 8, 1), (2, 11, 2),
(3, 6, 1);
