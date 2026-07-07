-- Users (cashiers / admins)
CREATE TABLE IF NOT EXISTS users (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    pin        VARCHAR(6)   NOT NULL,
    role       VARCHAR(20)  NOT NULL DEFAULT 'cashier',
    active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Businesses
CREATE TABLE IF NOT EXISTS businesses (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(150) NOT NULL,
    module     VARCHAR(50)  NOT NULL,
    active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Categories
CREATE TABLE IF NOT EXISTS categories (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER      NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Products
CREATE TABLE IF NOT EXISTS products (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER       NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    category_id INTEGER       REFERENCES categories(id) ON DELETE SET NULL,
    name        VARCHAR(200)  NOT NULL,
    barcode     VARCHAR(50)   UNIQUE,
    price       NUMERIC(10,3) NOT NULL DEFAULT 0,
    stock       INTEGER       NOT NULL DEFAULT 0,
    unit        VARCHAR(20)   NOT NULL DEFAULT 'pcs',
    active      BOOLEAN       NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_barcode     ON products(barcode);
CREATE INDEX IF NOT EXISTS idx_products_business_id ON products(business_id);

-- Sales
CREATE TABLE IF NOT EXISTS sales (
    id             SERIAL PRIMARY KEY,
    business_id    INTEGER       NOT NULL REFERENCES businesses(id),
    cashier_id     INTEGER       NOT NULL REFERENCES users(id),
    total          NUMERIC(10,3) NOT NULL,
    tax            NUMERIC(10,3) NOT NULL DEFAULT 0,
    discount       NUMERIC(10,3) NOT NULL DEFAULT 0,
    payment_method VARCHAR(20)   NOT NULL DEFAULT 'cash',
    cash_given     NUMERIC(10,3),
    change_due     NUMERIC(10,3),
    created_at     TIMESTAMP     NOT NULL DEFAULT NOW()
);

-- Sale items
CREATE TABLE IF NOT EXISTS sale_items (
    id         SERIAL PRIMARY KEY,
    sale_id    INTEGER       NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id INTEGER       NOT NULL REFERENCES products(id),
    name       VARCHAR(200)  NOT NULL,
    quantity   NUMERIC(10,3) NOT NULL,
    unit_price NUMERIC(10,3) NOT NULL,
    subtotal   NUMERIC(10,3) NOT NULL
);

-- Seed data
INSERT INTO users (name, pin, role)
VALUES ('Admin', '0000', 'admin');

INSERT INTO businesses (name, module)
VALUES ('My Market', 'market');