-- Add image support to products
ALTER TABLE products
    ADD COLUMN IF NOT EXISTS image_path VARCHAR(255);
