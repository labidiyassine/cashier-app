-- Add suppliers table
CREATE TABLE IF NOT EXISTS suppliers (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER       NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    name        VARCHAR(150)  NOT NULL,
    telephone   VARCHAR(50),
    address     TEXT,
    email       VARCHAR(150),
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_suppliers_business_id ON suppliers(business_id);
CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(name);

-- Add sub_categories table
CREATE TABLE IF NOT EXISTS sub_categories (
    id          SERIAL PRIMARY KEY,
    business_id INTEGER       NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    category_id INTEGER       NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    name        VARCHAR(100)  NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sub_categories_business_id ON sub_categories(business_id);
CREATE INDEX IF NOT EXISTS idx_sub_categories_category_id ON sub_categories(category_id);

-- Add supplier_id, initial_stock, sub_category_id to products
ALTER TABLE products
    ADD COLUMN IF NOT EXISTS supplier_id       INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS initial_stock     INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS sub_category_id   INTEGER REFERENCES sub_categories(id) ON DELETE SET NULL;

-- For backward compatibility, keep supplier_name but mark as deprecated
-- We'll use supplier_id going forward

-- Add supplier_id to sale_items for tracking supplier at sale time
ALTER TABLE sale_items
    ADD COLUMN IF NOT EXISTS supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL;