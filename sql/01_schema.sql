CREATE TABLE roles (
    role_id   SERIAL PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE users (
    user_id    SERIAL PRIMARY KEY,
    login      VARCHAR(100) NOT NULL UNIQUE,
    full_name  VARCHAR(200) NOT NULL,
    role_id    INTEGER NOT NULL REFERENCES roles(role_id)
);

CREATE TABLE products (
    product_id   SERIAL PRIMARY KEY,
    name         VARCHAR(200) NOT NULL,
    category     VARCHAR(50) NOT NULL CHECK (category IN
                 ('срезка','монобукет','авторский букет','композиция','горшечные')),
    supplier     VARCHAR(200),
    composition  TEXT,
    base_price   NUMERIC(10,2) NOT NULL CHECK (base_price >= 0),
    image_path   VARCHAR(500)
);

CREATE TABLE product_variants (
    variant_id   SERIAL PRIMARY KEY,
    product_id   INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    size_code    VARCHAR(10) NOT NULL,
    price        NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    UNIQUE (product_id, size_code)
);

CREATE TABLE stock_items (
    stock_id     SERIAL PRIMARY KEY,
    variant_id   INTEGER NOT NULL REFERENCES product_variants(variant_id) ON DELETE CASCADE,
    quantity     INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    UNIQUE (variant_id)
);

CREATE TABLE orders (
    order_id    SERIAL PRIMARY KEY,
    order_date  TIMESTAMP NOT NULL DEFAULT NOW(),
    user_id     INTEGER NOT NULL REFERENCES users(user_id)
);

CREATE TABLE order_items (
    item_id      SERIAL PRIMARY KEY,
    order_id     INTEGER NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    variant_id   INTEGER NOT NULL REFERENCES product_variants(variant_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0)
);