-- Skema PostgreSQL RetailCast; sinkron dengan app/models.py.
CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    store_id SMALLINT NOT NULL CHECK (store_id BETWEEN 1 AND 45),
    week_date DATE NOT NULL,
    holiday_flag BOOLEAN NOT NULL,
    temperature NUMERIC(6,2),
    fuel_price NUMERIC(6,3),
    cpi NUMERIC(8,3),
    unemployment NUMERIC(6,3),
    predicted_sales NUMERIC(14,2) NOT NULL,
    lower_bound NUMERIC(14,2),
    upper_bound NUMERIC(14,2),
    store_avg_sales NUMERIC(14,2),
    demand_level VARCHAR(10) NOT NULL CHECK (demand_level IN ('Rendah', 'Sedang', 'Tinggi')),
    model_name VARCHAR(50),
    model_version VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_predictions_created_at ON predictions (created_at);
CREATE INDEX IF NOT EXISTS ix_predictions_store_id ON predictions (store_id);
