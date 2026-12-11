-- ==========================================================
-- GALAXY SCHEMA DDL - ADIMETRICS DATA WAREHOUSE
-- ==========================================================

-- 1. DIMENSION TABLES
CREATE TABLE IF NOT EXISTS dim_currency (
    currency_key SERIAL PRIMARY KEY,
    currency_code VARCHAR(10) NOT NULL,
    exchange_rate NUMERIC(15, 4) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    customer_age INTEGER,
    customer_gender VARCHAR(20),
    data_source_type VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL,
    day_of_week INTEGER,
    day_name VARCHAR(20),
    day_of_month INTEGER,
    month INTEGER,
    month_name VARCHAR(20),
    year INTEGER
);

CREATE TABLE IF NOT EXISTS dim_retailer (
    retailer_key SERIAL PRIMARY KEY,
    retailer_id VARCHAR(50) NOT NULL,
    retailer_name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id VARCHAR(50) NOT NULL,
    category VARCHAR(100),
    product_name VARCHAR(150) NOT NULL,
    price_per_unit NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS dim_store (
    store_key SERIAL PRIMARY KEY,
    store_id VARCHAR(50) NOT NULL,
    store_type VARCHAR(50),
    city VARCHAR(100),
    state VARCHAR(100),
    region VARCHAR(100)
);

-- 2. AUDIT & LOGGING TABLE
CREATE TABLE IF NOT EXISTS etl_audit_log (
    log_id SERIAL PRIMARY KEY,
    run_timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    pipeline_name VARCHAR(100),
    rows_extracted INTEGER,
    rows_anomalies_fixed INTEGER,
    rows_loaded INTEGER,
    status VARCHAR(20)
);

-- 3. FACT TABLES
CREATE TABLE IF NOT EXISTS fact_exchange_rate (
    exchange_key SERIAL PRIMARY KEY,
    date_key INTEGER REFERENCES dim_date(date_key),
    currency_key INTEGER REFERENCES dim_currency(currency_key),
    daily_rate NUMERIC(15, 4),
    data_source_type VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS fact_sales (
    sales_key SERIAL PRIMARY KEY,
    invoice_id VARCHAR(50),
    date_key INTEGER REFERENCES dim_date(date_key),
    product_key INTEGER REFERENCES dim_product(product_key),
    store_key INTEGER REFERENCES dim_store(store_key),
    customer_key INTEGER REFERENCES dim_customer(customer_key),
    retailer_key INTEGER REFERENCES dim_retailer(retailer_key),
    currency_key INTEGER REFERENCES dim_currency(currency_key),
    units_sold INTEGER,
    price_per_unit NUMERIC(12, 2),
    total_sales_usd NUMERIC(15, 2),
    total_sales_idr NUMERIC(18, 2),
    operating_profit NUMERIC(15, 2),
    operating_margin NUMERIC(6, 4),
    data_source_type VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS fact_inventory (
    inventory_key SERIAL PRIMARY KEY,
    date_key INTEGER REFERENCES dim_date(date_key),
    product_key INTEGER REFERENCES dim_product(product_key),
    store_key INTEGER REFERENCES dim_store(store_key),
    quantity_on_hand INTEGER,
    quantity_received INTEGER,
    stock_value NUMERIC(15, 2),
    data_source_type VARCHAR(30)
);
