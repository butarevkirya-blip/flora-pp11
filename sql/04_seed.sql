INSERT INTO roles (role_name) VALUES ('admin'), ('manager'), ('user');

INSERT INTO users (login, full_name, role_id) VALUES
('ivan_admin', 'Иванов Иван (админ)', 1),
('petr_manager', 'Петров Пётр (менеджер)', 2),
('anna_user', 'Сидорова Анна (клиент)', 3);

INSERT INTO products (name, category, supplier, composition, base_price, image_path) VALUES
('Розы красные 51 шт.', 'монобукет', 'Питомник «Южный»', 'Роза красная 51 шт.', 4500, 'resources/roses.jpg'),
('Букет «Нежность»', 'авторский букет', 'Флора', 'Пион, эустома, зелень', 3200, NULL),
('Гортензия в горшке', 'горшечные', 'Питомник «Северный»', 'Гортензия метельчатая', 1800, 'resources/hydrangea.jpg');

INSERT INTO product_variants (product_id, size_code, price) VALUES
(1, 'M', 4500), (1, 'L', 6500),
(2, 'S', 2500), (2, 'M', 3200),
(3, 'M', 1800);

INSERT INTO stock_items (variant_id, quantity) VALUES
(1, 10), (2, 2),
(3, 5), (4, 1),
(5, 4);