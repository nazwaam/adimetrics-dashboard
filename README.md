# ADIMETRICS — Enterprise Data Warehouse & Business Intelligence Dashboard

Sistem *Business Intelligence* dan *Data Warehouse* berbasis **Galaxy Schema** untuk analisis kinerja penjualan ritel **Adidas US Sales** menggunakan PostgreSQL, Python ETL, dan Streamlit.

## Struktur Repositori

- `Adidas US Sales Datasets.xlsx` : Dataset mentah (*raw data*) transaksi penjualan Adidas US (9.648 baris, 13 atribut).
- `etl_adidas_dwh.py` : Skrip utama *Data Pipeline* (Extract dari Excel & API kurs USD-IDR, in-memory staging, Transform & data quality cleaning, Load ke PostgreSQL, error handling, dan audit logging).
- `dashboard_adidas.py` : *Source code* antarmuka dashboard interaktif berbasis Streamlit dan Plotly.
- `schema.sql` : Skrip DDL SQL untuk pembentukan 6 tabel dimensi, 3 tabel fakta, dan 1 tabel audit log.
- `validation_queries.sql` : Kueri SQL untuk validasi jumlah baris, pengecekan *null*, dan rekonsiliasi metrik penjualan.
- `dwh_export/` : Hasil ekspor data bersih (*processed data* & *snapshot backup* CSV otomatis pasca-ETL).
- `assets_adidas/` : Aset visual pendukung antarmuka dashboard.
- `.env.example` : Template konfigurasi koneksi database PostgreSQL.
- `requirements.txt` : Daftar dependensi pustaka Python.

## Arsitektur Data Warehouse (Galaxy Schema)

- **Fact Tables:** `fact_sales`, `fact_inventory`, `fact_exchange_rate`
- **Dimension Tables:** `dim_date`, `dim_product`, `dim_store`, `dim_customer`, `dim_retailer`, `dim_currency`
- **Governance & Audit Table:** `etl_audit_log`

## Cara Instalasi & Menjalankan Proyek

1. **Clone repositori ini:**
   ```bash
   git clone [https://github.com/nazwaam/adimetrics-dashboard.git](https://github.com/nazwaam/adimetrics-dashboard.git)
   cd adimetrics-dashboard
