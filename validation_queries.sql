-- ==========================================================
-- DATA WAREHOUSE VALIDATION & RECONCILIATION QUERIES
-- ==========================================================

-- 1. Validasi Jumlah Baris (Row Count) Seluruh Tabel DWH
SELECT 'dim_currency' AS table_name, COUNT(*) AS total_rows FROM dim_currency
UNION ALL
SELECT 'dim_customer', COUNT(*) FROM dim_customer
UNION ALL
SELECT 'dim_date', COUNT(*) FROM dim_date
UNION ALL
SELECT 'dim_product', COUNT(*) FROM dim_product
UNION ALL
SELECT 'dim_retailer', COUNT(*) FROM dim_retailer
UNION ALL
SELECT 'dim_store', COUNT(*) FROM dim_store
UNION ALL
SELECT 'fact_sales', COUNT(*) FROM fact_sales
UNION ALL
SELECT 'fact_inventory', COUNT(*) FROM fact_inventory
UNION ALL
SELECT 'fact_exchange_rate', COUNT(*) FROM fact_exchange_rate
UNION ALL
SELECT 'etl_audit_log', COUNT(*) FROM etl_audit_log;

-- 2. Validasi Agregasi Metrik Utama pada fact_sales
SELECT 
    COUNT(*) AS total_transaksi,
    SUM(units_sold) AS total_unit_terjual,
    SUM(total_sales_usd) AS total_penjualan_usd,
    SUM(total_sales_idr) AS total_penjualan_idr,
    SUM(operating_profit) AS total_laba_operasional_usd,
    ROUND(AVG(operating_margin) * 100, 2) AS rata_rata_margin_persen
FROM fact_sales;

-- 3. Pengecekan Null / Missing Values pada Foreign Keys fact_sales
SELECT 
    COUNT(*) FILTER (WHERE date_key IS NULL) AS null_date,
    COUNT(*) FILTER (WHERE product_key IS NULL) AS null_product,
    COUNT(*) FILTER (WHERE store_key IS NULL) AS null_store,
    COUNT(*) FILTER (WHERE customer_key IS NULL) AS null_customer,
    COUNT(*) FILTER (WHERE retailer_key IS NULL) AS null_retailer,
    COUNT(*) FILTER (WHERE currency_key IS NULL) AS null_currency
FROM fact_sales;

-- 4. Pengecekan Log Eksekusi Pipeline ETL Terbaru
SELECT * FROM etl_audit_log ORDER BY run_timestamp DESC LIMIT 5;
