CREATE TABLE IF NOT EXISTS app_settings (
    business_id    INTEGER PRIMARY KEY REFERENCES businesses(id) ON DELETE CASCADE,
    language       VARCHAR(10) NOT NULL DEFAULT 'en',
    logo_path      VARCHAR(255),
    day_started_at TIMESTAMP,
    updated_at     TIMESTAMP NOT NULL DEFAULT NOW()
);