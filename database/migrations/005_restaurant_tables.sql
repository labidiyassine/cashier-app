CREATE TABLE IF NOT EXISTS restaurant_categories (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS restaurant_tables (
    id              SERIAL PRIMARY KEY,
    business_id     INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    name            VARCHAR(50) NOT NULL,
    seats           INTEGER NOT NULL DEFAULT 2,
    zone            VARCHAR(50),
    status          VARCHAR(20) NOT NULL DEFAULT 'free',
    current_sale_id INTEGER,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS restaurant_orders (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    table_id    INTEGER NOT NULL REFERENCES restaurant_tables(id) ON DELETE CASCADE,
    cashier_id  INTEGER NOT NULL REFERENCES users(id),
    status      VARCHAR(20) NOT NULL DEFAULT 'open',
    created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
    closed_at   TIMESTAMP
);

CREATE TABLE IF NOT EXISTS restaurant_order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES restaurant_orders(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    name        VARCHAR(200) NOT NULL,
    category_id INTEGER REFERENCES restaurant_categories(id) ON DELETE SET NULL,
    quantity    NUMERIC(10,3) NOT NULL DEFAULT 1,
    unit_price  NUMERIC(10,3) NOT NULL,
    subtotal    NUMERIC(10,3) NOT NULL,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);
