import pandas as pd
import numpy as np
import requests
from sqlalchemy import create_engine, text
from datetime import datetime

# ==========================================
# KONFIGURASI DATABASE & FILE
# ==========================================
DB_USER = "postgres"
DB_PASS = "awa123"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "dwh_adidas_uas"
FILE_PATH = "Adidas US Sales Datasets.xlsx"

engine = create_engine(f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

def run_etl():
    print(f"[{datetime.now()}] Memulai Pipeline ETL Adidas DWH...")
    
    # ------------------------------------------
    # 1. EXTRACT
    # ------------------------------------------
    if FILE_PATH.endswith(".csv"):
        df = pd.read_csv(FILE_PATH)
    else:
        df = pd.read_excel(FILE_PATH)
        if "Retailer" not in df.columns:
            df = pd.read_excel(FILE_PATH, skiprows=4)

    df = df.dropna(subset=["Retailer", "Invoice Date"]).copy()
    rows_extracted = len(df)
    print(f"[EXTRACT] Berhasil membaca {rows_extracted} baris data transaksi Adidas.")

    # Tarik Kurs Real-Time USD ke IDR dari API
    try:
        resp = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10).json()
        usd_to_idr = float(resp["rates"]["IDR"])
        print(f"[EXTRACT API] Kurs USD -> IDR berhasil diambil: Rp {usd_to_idr:,.2f}")
    except Exception:
        usd_to_idr = 16000.00
        print(f"[EXTRACT API] Menggunakan kurs fallback: Rp {usd_to_idr:,.2f}")

    # ------------------------------------------
    # 2. TRANSFORM & DATA QUALITY CLEANING
    # ------------------------------------------
    for col in ["Price per Unit", "Total Sales", "Operating Profit"]:
        if df[col].dtype == object:
            df[col] = df[col].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False).astype(float)
    
    if df["Units Sold"].dtype == object:
        df["Units Sold"] = df["Units Sold"].astype(str).str.replace(",", "", regex=False).astype(int)

    if df["Operating Margin"].dtype == object:
        df["Operating Margin"] = df["Operating Margin"].astype(str).str.replace("%", "", regex=False).astype(float) / 100.0

    # DETEKSI & KOREKSI ANOMALI TOTAL SALES 10X LIPAT
    expected_sales = df["Price per Unit"] * df["Units Sold"]
    anomali_mask = (df["Total Sales"] - expected_sales).abs() > 1.0
    rows_anomalies_fixed = int(anomali_mask.sum())

    df.loc[anomali_mask, "Total Sales"] = expected_sales[anomali_mask]
    df["Operating Profit"] = df["Total Sales"] * df["Operating Margin"]
    df["total_sales_idr"] = df["Total Sales"] * usd_to_idr
    print(f"[TRANSFORM] Anomali Total Sales diperbaiki: {rows_anomalies_fixed} baris.")

    # Format Tanggal & Date Key (YYYYMMDD)
    df["Invoice Date"] = pd.to_datetime(df["Invoice Date"])
    df["date_key"] = df["Invoice Date"].dt.strftime("%Y%m%d").astype(int)

    # ------------------------------------------
    # 3. LOAD KE DIMENSI & FAKTA (POSTGRESQL)
    # ------------------------------------------
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE fact_sales, fact_inventory, fact_exchange_rate, dim_date, dim_product, dim_store, dim_customer, dim_currency, dim_retailer RESTART IDENTITY CASCADE;"))

    # A. Load dim_date
    dates = df[["date_key", "Invoice Date"]].drop_duplicates().copy()
    dates["full_date"] = dates["Invoice Date"].dt.date
    dates["day_of_week"] = dates["Invoice Date"].dt.dayofweek + 1
    dates["day_name"] = dates["Invoice Date"].dt.day_name()
    dates["day_of_month"] = dates["Invoice Date"].dt.day
    dates["month"] = dates["Invoice Date"].dt.month
    dates["month_name"] = dates["Invoice Date"].dt.month_name()
    dates["year"] = dates["Invoice Date"].dt.year
    dates.drop(columns=["Invoice Date"]).to_sql("dim_date", engine, if_exists="append", index=False)

    # B. Load dim_product
    products = df[["Product", "Price per Unit"]].drop_duplicates(subset=["Product"]).copy()
    products["product_id"] = ["PROD-" + str(i+1).zfill(3) for i in range(len(products))]
    products["category"] = products["Product"].apply(lambda x: "Apparel" if "Apparel" in x else "Footwear")
    products = products.rename(columns={"Product": "product_name", "Price per Unit": "price_per_unit"})
    products[["product_id", "category", "product_name", "price_per_unit"]].to_sql("dim_product", engine, if_exists="append", index=False)

    # C. Load dim_store
    stores = df[["Sales Method", "City", "State", "Region"]].drop_duplicates().copy()
    stores["store_id"] = ["STR-" + str(i+1).zfill(4) for i in range(len(stores))]
    stores = stores.rename(columns={"Sales Method": "store_type", "City": "city", "State": "state", "Region": "region"})
    stores[["store_id", "store_type", "city", "state", "region"]].to_sql("dim_store", engine, if_exists="append", index=False)

    # D. Load dim_retailer 
    retailers = df[["Retailer"]].drop_duplicates().copy()
    retailers["retailer_id"] = ["RET-" + str(i+1).zfill(3) for i in range(len(retailers))]
    retailers = retailers.rename(columns={"Retailer": "retailer_name"})
    retailers[["retailer_id", "retailer_name"]].to_sql("dim_retailer", engine, if_exists="append", index=False)

    # E. Load dim_currency
    curr_df = pd.DataFrame([
        {"currency_code": "USD", "exchange_rate": 1.0000},
        {"currency_code": "IDR", "exchange_rate": usd_to_idr}
    ])
    curr_df.to_sql("dim_currency", engine, if_exists="append", index=False)

    # F. Load dim_customer (Simulated Enrichment - 200 profil pelanggan)
    np.random.seed(42)
    cust_df = pd.DataFrame({
        "customer_id": ["CUST-" + str(i+1).zfill(4) for i in range(200)],
        "customer_age": np.random.randint(18, 56, size=200),
        "customer_gender": np.random.choice(["Male", "Female"], size=200),
        "data_source_type": "Simulated Enrichment"
    })
    cust_df.to_sql("dim_customer", engine, if_exists="append", index=False)

    # Ambil Surrogate Keys dari PostgreSQL
    db_prod = pd.read_sql("SELECT product_key, product_name FROM dim_product", engine)
    db_store = pd.read_sql("SELECT store_key, store_type, city, state, region FROM dim_store", engine)
    db_ret = pd.read_sql("SELECT retailer_key, retailer_name FROM dim_retailer", engine)
    db_curr = pd.read_sql("SELECT currency_key, currency_code FROM dim_currency", engine)
    db_cust = pd.read_sql("SELECT customer_key FROM dim_customer", engine)

    # Gabungkan Key untuk fact_sales
    fact_sales = df.merge(db_prod, left_on="Product", right_on="product_name") \
                   .merge(db_store, left_on=["Sales Method", "City", "State", "Region"], right_on=["store_type", "city", "state", "region"]) \
                   .merge(db_ret, left_on="Retailer", right_on="retailer_name")

    idr_key = int(db_curr.loc[db_curr["currency_code"] == "IDR", "currency_key"].values[0])
    fact_sales["currency_key"] = idr_key
    fact_sales["customer_key"] = np.random.choice(db_cust["customer_key"], size=len(fact_sales))
    fact_sales["invoice_id"] = ["INV-" + str(i+1).zfill(6) for i in range(len(fact_sales))]
    fact_sales["data_source_type"] = "Real Data"

    fact_sales_final = fact_sales[[
        "invoice_id", "date_key", "product_key", "store_key", "customer_key",
        "retailer_key", "currency_key", "Units Sold", "Price per Unit",
        "Total Sales", "total_sales_idr", "Operating Profit", "Operating Margin", "data_source_type"
    ]].rename(columns={
        "Units Sold": "units_sold",
        "Price per Unit": "price_per_unit",
        "Total Sales": "total_sales_usd",
        "Operating Profit": "operating_profit",
        "Operating Margin": "operating_margin"
    })
    fact_sales_final.to_sql("fact_sales", engine, if_exists="append", index=False)

    # G. Load fact_exchange_rate (Real Data API)
    fact_er = dates[["date_key"]].copy()
    fact_er["currency_key"] = idr_key
    fact_er["daily_rate"] = usd_to_idr
    fact_er["data_source_type"] = "Real Data (API)"
    fact_er.to_sql("fact_exchange_rate", engine, if_exists="append", index=False)

    # H. Load fact_inventory (Simulated Enrichment)
    sample_inv = fact_sales_final[["date_key", "product_key", "store_key", "price_per_unit"]].drop_duplicates().head(1000).copy()
    sample_inv["quantity_on_hand"] = np.random.randint(20, 300, size=len(sample_inv))
    sample_inv["quantity_received"] = np.random.randint(10, 100, size=len(sample_inv))
    sample_inv["stock_value"] = sample_inv["quantity_on_hand"] * sample_inv["price_per_unit"]
    sample_inv["data_source_type"] = "Simulated Enrichment"
    sample_inv[["date_key", "product_key", "store_key", "quantity_on_hand", "quantity_received", "stock_value", "data_source_type"]].to_sql("fact_inventory", engine, if_exists="append", index=False)

    # 4. CATAT KE TABEL AUDIT LOG (DATA GOVERNANCE)
    rows_loaded = len(fact_sales_final)
    audit_df = pd.DataFrame([{
        "pipeline_name": "ETL_Adidas_DWH_Galaxy",
        "rows_extracted": rows_extracted,
        "rows_anomalies_fixed": rows_anomalies_fixed,
        "rows_loaded": rows_loaded,
        "status": "Success"
    }])
    audit_df.to_sql("etl_audit_log", engine, if_exists="append", index=False)

    print(f"[LOAD] Berhasil memuat {rows_loaded} baris ke fact_sales & mencatat ke etl_audit_log.")
    print("=== PIPELINE ETL SELESAI DENGAN SUKSES ===")

if __name__ == "__main__":
    run_etl()