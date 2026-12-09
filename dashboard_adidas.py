import os
import re
import json
import base64
import urllib.parse
import urllib.request
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine

# ==============================================================================
# KONFIGURASI HALAMAN
# ==============================================================================
st.set_page_config(
    page_title="ADIMETRICS | Adidas US Retail Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

# PALET WARNA
PISTACHIO = "#B9C255"
PISTACHIO_DK = "#646D17"
PISTACHIO_SOFT = "#F1F4D1"
FROST = "#E6F1FA"
ICED_DENIM = "#5798D7"
NAVY = "#162944"
NAVY_MID = "#223E66"
WHITE = "#FFFFFF"
BORDER = "#D2E2F1"
MUTED = "#5E728A"

CHART_SEQ = [NAVY, ICED_DENIM, PISTACHIO, "#9DC3E8", PISTACHIO_DK, NAVY_MID]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets_adidas")
os.makedirs(ASSETS_DIR, exist_ok=True)


def html(s):
    """Rapikan HTML agar tidak dianggap blok kode oleh Markdown Streamlit."""
    return re.sub(r"\s*\n\s*", " ", s).strip()


# ==============================================================================
# KATALOG PRODUK & AUTO-SEARCH WIKIMEDIA COMMONS API ASLI
# ==============================================================================
ADIDAS_PRODUCTS = {
    "Men's Street Footwear": {
        "subtitle": "Adidas Samba / Originals",
        "tag": "Footwear",
        "prefix": "men_street",
        "mono": "MS",
        "query": "Adidas Samba shoes",
    },
    "Women's Street Footwear": {
        "subtitle": "Adidas Stan Smith",
        "tag": "Footwear",
        "prefix": "women_street",
        "mono": "WS",
        "query": "Adidas Stan Smith",
    },
    "Men's Athletic Footwear": {
        "subtitle": "Adidas Ultraboost",
        "tag": "Footwear",
        "prefix": "men_athletic",
        "mono": "MA",
        "query": "Adidas Ultraboost",
    },
    "Women's Athletic Footwear": {
        "subtitle": "Adidas Running Shoes",
        "tag": "Footwear",
        "prefix": "women_athletic",
        "mono": "WA",
        "query": "Adidas running shoes",
    },
    "Men's Apparel": {
        "subtitle": "Adidas Track Jacket",
        "tag": "Apparel",
        "prefix": "men_apparel",
        "mono": "MP",
        "query": "Adidas track jacket",
    },
    "Women's Apparel": {
        "subtitle": "Adidas Sportswear Jersey",
        "tag": "Apparel",
        "prefix": "women_apparel",
        "mono": "WP",
        "query": "Adidas jersey shirt",
    },
}


def fetch_wikimedia_image(search_query, save_path):
    """Mencari foto asli via API resmi Wikimedia Commons dan menyimpannya ke lokal."""
    headers = {"User-Agent": "AdidasRetailDashboard/2.0 (Academic Project; Python urllib)"}
    encoded_q = urllib.parse.quote(f"filetype:bitmap {search_query}")
    api_url = (
        f"https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrsearch={encoded_q}&gsrnamespace=6&gsrlimit=5&prop=imageinfo"
        f"&iiprop=url&iiurlwidth=500&format=json"
    )
    req = urllib.request.Request(api_url, headers=headers)
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        for page_id in sorted(pages.keys()):
            ii = pages[page_id].get("imageinfo", [{}])[0]
            img_url = ii.get("thumburl") or ii.get("url")
            if img_url and any(img_url.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp"]):
                img_req = urllib.request.Request(img_url, headers=headers)
                with urllib.request.urlopen(img_req, timeout=8) as img_resp:
                    img_bytes = img_resp.read()
                    if len(img_bytes) > 3000:
                        with open(save_path, "wb") as f:
                            f.write(img_bytes)
                        return True
    return False


@st.cache_resource
def prepare_local_images():
    """Mengunduh gambar produk Adidas asli ke folder assets_adidas sekali saja."""
    for pname, meta in ADIDAS_PRODUCTS.items():
        prefix = meta["prefix"]
        found = False
        for folder in [BASE_DIR, ASSETS_DIR]:
            for ext in ["png", "jpg", "jpeg", "webp"]:
                fpath = os.path.join(folder, f"{prefix}.{ext}")
                if os.path.exists(fpath) and os.path.getsize(fpath) > 2000:
                    found = True
                    break
        if not found:
            try:
                fetch_wikimedia_image(meta["query"], os.path.join(ASSETS_DIR, f"{prefix}.jpg"))
            except Exception:
                pass


prepare_local_images()


def product_image(product_name):
    """Mengembalikan Data URI Base64 dari file lokal."""
    meta = ADIDAS_PRODUCTS.get(product_name, {})
    prefix = meta.get("prefix", "")
    for folder in [BASE_DIR, ASSETS_DIR]:
        for ext in ["png", "jpg", "jpeg", "webp"]:
            fpath = os.path.join(folder, f"{prefix}.{ext}")
            if os.path.exists(fpath) and os.path.getsize(fpath) > 2000:
                mime = "image/jpeg" if ext in ["jpg", "jpeg"] else f"image/{ext}"
                with open(fpath, "rb") as f:
                    return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"
    return None


# ==============================================================================
# SESSION STATE
# ==============================================================================
st.session_state.setdefault("nav_page", "Overview")

# ==============================================================================
# CSS (EXECUTIVE BENTO UI + FIX IKON TOGGLE SIDEBAR)
# ==============================================================================
CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Outfit:wght@500;600;700;800&display=swap');

html, body, .stApp, .stApp p, .stApp label, .stApp button,
.stApp input, [data-testid="stMarkdownContainer"] {{ font-family: 'Inter', sans-serif; }}

/* Kembalikan font ikon Material Symbols bawaan Streamlit agar tidak muncul teks 'e_arrow_right' */
[data-testid="stIconMaterial"],
button[data-testid="stExpandSidebarButton"] span,
button[data-testid="stSidebarCollapseButton"] span,
[data-testid="collapsedControl"] span {{
    font-family: 'Material Symbols Rounded' !important;
    font-weight: normal !important;
    font-style: normal !important;
}}

/* Sembunyikan menu & footer bawaan, biarkan header transparan agar tombol sidebar tetap muncul */
#MainMenu, footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{
    background: transparent !important;
    height: 3rem !important;
}}
[data-testid="stToolbar"] {{
    right: 1rem;
}}

/* Styling tombol buka/tutup sidebar agar rapi dan selalu terlihat */
button[data-testid="stExpandSidebarButton"],
button[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"] button {{
    background: {NAVY} !important;
    color: {PISTACHIO} !important;
    border: 1px solid {ICED_DENIM} !important;
    border-radius: 10px !important;
    box-shadow: 0 4px 12px rgba(22,41,68,.2) !important;
    opacity: 1 !important;
    visibility: visible !important;
}}
button[data-testid="stExpandSidebarButton"] svg,
button[data-testid="stSidebarCollapseButton"] svg,
[data-testid="collapsedControl"] svg,
button[data-testid="stExpandSidebarButton"] span,
button[data-testid="stSidebarCollapseButton"] span,
[data-testid="collapsedControl"] span {{
    fill: {PISTACHIO} !important;
    color: {PISTACHIO} !important;
}}

.stApp {{ background: #EBF2F9; color: {NAVY}; }}
.block-container {{ padding: 1.4rem 2.2rem 2.8rem 2.2rem !important; max-width: 1480px; }}

/* SIDEBAR */
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {NAVY} 0%, #0E1B2E 100%); border-right: none; }}
section[data-testid="stSidebar"] > div {{ padding: 1.6rem 1.15rem; }}
section[data-testid="stSidebar"] label {{ color: #9FBEDD !important; font-size: 11.5px !important; font-weight: 600 !important; }}
section[data-testid="stSidebar"] div.stButton > button {{
    width: 100%; display: flex; justify-content: flex-start; background: transparent;
    color: #C9DCEE; border: none; border-radius: 11px; padding: 10px 14px;
    font-weight: 600; font-size: 13.5px; box-shadow: none; margin-bottom: 4px; transition: all .18s ease;
}}
section[data-testid="stSidebar"] div.stButton > button p {{ text-align: left !important; margin: 0; color: inherit; }}
section[data-testid="stSidebar"] div.stButton > button:hover {{ background: rgba(87,152,215,.16); color: #FFF; transform: translateX(2px); }}
section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
    background: linear-gradient(90deg, rgba(185,194,85,.25), rgba(185,194,85,.05));
    color: #FFF; box-shadow: inset 3px 0 0 {PISTACHIO}; font-weight: 700;
}}

/* DROPDOWN SIDEBAR */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
    background: {NAVY_MID} !important;
    border: 1px solid #34527D !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}}
section[data-testid="stSidebar"] div[data-baseweb="select"] > div:focus-within,
section[data-testid="stSidebar"] div[data-baseweb="select"] > div:hover {{
    border-color: {PISTACHIO} !important;
    box-shadow: 0 0 0 1px {PISTACHIO} !important;
}}
section[data-testid="stSidebar"] div[data-baseweb="select"] span,
section[data-testid="stSidebar"] div[data-baseweb="select"] div,
section[data-testid="stSidebar"] div[data-baseweb="select"] svg {{ color: #FFF !important; fill: #FFF !important; }}

/* DROPDOWN TOOLBAR UTAMA */
div[data-testid="stMain"] div[data-baseweb="select"] > div {{
    background: #F6FAFE !important;
    border: 1px solid {BORDER} !important;
    border-radius: 11px !important;
    box-shadow: none !important;
    min-height: 40px !important;
}}
div[data-testid="stMain"] div[data-baseweb="select"] > div:hover,
div[data-testid="stMain"] div[data-baseweb="select"] > div:focus-within {{
    border-color: {ICED_DENIM} !important;
    box-shadow: 0 0 0 1px {ICED_DENIM} !important;
    background: #FFFFFF !important;
}}
div[data-testid="stMain"] div[data-baseweb="select"] span,
div[data-testid="stMain"] div[data-baseweb="select"] div {{
    color: {NAVY} !important;
    font-weight: 600 !important;
    font-size: 13px !important;
}}
div[data-testid="stMain"] div[data-baseweb="select"] svg {{
    fill: {NAVY} !important;
}}

.sb-brand {{ padding: 4px 4px 18px 4px; margin-bottom: 16px; border-bottom: 1px solid rgba(255,255,255,.1); }}
.sb-logo {{ font-family: 'Outfit'; font-size: 23px; font-weight: 800; letter-spacing: .8px; color: #FFF; }}
.sb-logo span {{ color: {PISTACHIO}; }}
.sb-tag {{ font-size: 11px; color: #8FB2D4; margin-top: 3px; }}
.sb-section {{ font-size: 10px; font-weight: 700; letter-spacing: 1.2px; color: #7FA3C8; text-transform: uppercase; margin: 22px 0 10px 4px; }}
.sb-author {{ margin-top: 30px; padding: 14px; border-radius: 12px; background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08); }}
.sb-author .k {{ font-size: 9.5px; color: {PISTACHIO}; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; }}
.sb-author .n {{ font-size: 13.5px; font-weight: 700; color: #FFF; margin-top: 4px; }}
.sb-author .m {{ font-size: 11px; color: #8FB2D4; margin-top: 2px; }}

.toolbar-lbl {{
    font-size: 10.5px; font-weight: 700; color: {MUTED};
    text-transform: uppercase; letter-spacing: .8px; margin-bottom: 5px;
}}
.toolbar-badge {{
    display: inline-flex; align-items: center; gap: 7px;
    background: {PISTACHIO_SOFT}; color: {NAVY}; border: 1px solid #DCE29E;
    padding: 8px 14px; border-radius: 11px; font-size: 12px; font-weight: 700;
    width: 100%; justify-content: center;
}}
.toolbar-dot {{
    width: 7px; height: 7px; border-radius: 50%; background: {PISTACHIO_DK}; display: inline-block;
}}

/* HERO */
.hero {{
    position: relative; overflow: hidden; border-radius: 20px; padding: 28px 34px; color: #FFF;
    background: linear-gradient(125deg, {NAVY} 0%, {NAVY_MID} 58%, {ICED_DENIM} 135%);
    display: grid; grid-template-columns: 1.55fr 1fr; gap: 32px; align-items: center;
    box-shadow: 0 14px 32px rgba(22,41,68,.16);
}}
.hero::after {{
    content: ""; position: absolute; right: -80px; top: -100px; width: 290px; height: 290px;
    border-radius: 50%; background: radial-gradient(circle, rgba(185,194,85,.36), rgba(185,194,85,0) 70%);
}}
.hero > * {{ position: relative; z-index: 1; }}
.hero-crumb {{ display: inline-block; font-size: 10px; font-weight: 800; color: {NAVY}; background: {PISTACHIO};
    padding: 4px 11px; border-radius: 999px; letter-spacing: 1px; text-transform: uppercase; }}
.hero-title {{ font-family: 'Outfit'; font-size: 27px; font-weight: 800; line-height: 1.2; margin: 11px 0 9px 0; letter-spacing: -.5px; }}
.hero-desc {{ font-size: 13px; color: #D4E6F6; line-height: 1.6; margin: 0; max-width: 610px; }}
.chips {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 15px; }}
.chip {{ font-size: 11px; font-weight: 600; padding: 4px 12px; border: 1px solid rgba(255,255,255,.25);
    color: #FFF; border-radius: 999px; background: rgba(255,255,255,.07); }}
.chip.on {{ background: #FFF; color: {NAVY}; border-color: #FFF; font-weight: 700; }}
.insight-box {{ background: rgba(14,27,46,.42); border: 1px solid rgba(255,255,255,.16); border-radius: 16px; padding: 18px 20px; backdrop-filter: blur(8px); }}
.insight-head {{ font-size: 10.5px; font-weight: 800; color: {PISTACHIO}; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; }}
.insight-item {{ font-size: 13px; color: #F4F8FC; line-height: 1.55; margin-bottom: 10px; }}
.insight-item:last-child {{ margin-bottom: 0; }}
.insight-item b {{ color: {PISTACHIO}; font-weight: 700; }}

/* KPI */
.kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 16px; }}
.kpi {{ background: #FFF; border-radius: 16px; padding: 18px 20px; border: 1px solid {BORDER}; position: relative; overflow: hidden; box-shadow: 0 4px 14px rgba(22,41,68,.04); }}
.kpi::before {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: {ICED_DENIM}; }}
.kpi.pist::before {{ background: {PISTACHIO}; }}
.kpi-lbl {{ font-size: 10.5px; font-weight: 700; color: {MUTED}; text-transform: uppercase; letter-spacing: .8px; }}
.kpi-v {{ font-family: 'Outfit'; font-size: 28px; font-weight: 800; color: {NAVY}; margin: 6px 0 4px 0; letter-spacing: -.7px; line-height: 1.1; }}
.kpi-s {{ font-size: 11.5px; color: {MUTED}; font-weight: 500; }}

/* SECTION */
.sec {{ display: flex; align-items: center; gap: 11px; margin: 26px 0 14px 0; }}
.sec-no {{ font-family: 'Outfit'; font-size: 11px; font-weight: 800; color: {NAVY}; background: {PISTACHIO}; width: 26px; height: 26px;
    border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; }}
.sec-title {{ font-family: 'Outfit'; font-size: 18px; font-weight: 700; color: {NAVY}; }}
.sec-sub {{ font-size: 11.5px; color: {MUTED}; margin-left: auto; background: #FFF; padding: 4px 12px; border-radius: 999px; border: 1px solid {BORDER}; font-weight: 600; }}

/* PRODUCT GRID */
.pgrid {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px; }}
.pcard {{ background: #FFF; border-radius: 18px; padding: 10px 10px 15px 10px; border: 1px solid {BORDER}; display: flex; flex-direction: column; transition: transform .22s ease, box-shadow .22s ease; box-shadow: 0 4px 12px rgba(22,41,68,.04); }}
.pcard:hover {{ transform: translateY(-4px); box-shadow: 0 14px 28px rgba(22,41,68,.12); border-color: {ICED_DENIM}; }}
.pcard.top {{ background: linear-gradient(180deg, {NAVY} 0%, #1C3557 100%); border-color: {NAVY}; }}
.pimg {{ height: 145px; border-radius: 13px; overflow: hidden; position: relative; display: flex; align-items: center; justify-content: center; background: #F5F8FC; }}
.pimg img {{ width: 100%; height: 100%; object-fit: cover; display: block; transition: transform .3s ease; }}
.pcard:hover .pimg img {{ transform: scale(1.05); }}
.pimg .mono {{ font-family: 'Outfit'; font-size: 32px; font-weight: 800; color: rgba(22,41,68,.85); letter-spacing: -1px; }}
.prank {{ position: absolute; top: 8px; left: 8px; background: {NAVY}; color: {PISTACHIO}; font-size: 10px; font-weight: 800; padding: 3px 8px; border-radius: 999px; box-shadow: 0 2px 6px rgba(0,0,0,.2); }}
.pshare {{ position: absolute; top: 8px; right: 8px; background: rgba(255,255,255,.94); color: {PISTACHIO_DK}; font-size: 10.5px; font-weight: 800; padding: 3px 8px; border-radius: 999px; }}
.ptag {{ position: absolute; bottom: 8px; left: 8px; background: rgba(22,41,68,.78); color: #FFF; font-size: 9.5px; font-weight: 600; padding: 2px 8px; border-radius: 6px; backdrop-filter: blur(4px); }}
.pbody {{ padding: 12px 6px 0 6px; display: flex; flex-direction: column; flex: 1; }}
.pname {{ font-size: 12.5px; font-weight: 700; color: {NAVY}; line-height: 1.3; min-height: 32px; }}
.psub {{ font-size: 11px; color: {MUTED}; margin-top: 2px; min-height: 18px; }}
.prev {{ font-family: 'Outfit'; font-size: 18px; font-weight: 800; color: {NAVY}; margin-top: 8px; }}
.pbar {{ height: 5px; background: {FROST}; border-radius: 999px; margin-top: 10px; overflow: hidden; }}
.pbar > div {{ height: 100%; background: linear-gradient(90deg, {ICED_DENIM}, {PISTACHIO}); border-radius: 999px; }}
.pcard.top .pname, .pcard.top .prev {{ color: #FFF; }}
.pcard.top .psub {{ color: #9FBEDD; }}
.pcard.top .pbar {{ background: rgba(255,255,255,.14); }}

/* PANEL */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: #FFF !important; border-radius: 18px !important; border: 1px solid {BORDER} !important; box-shadow: 0 6px 18px rgba(22,41,68,.04) !important;
}}
.chart-title {{ font-family: 'Outfit'; font-size: 16px; font-weight: 700; color: {NAVY}; }}
.chart-sub {{ font-size: 11.5px; color: {MUTED}; margin: 2px 0 8px 0; }}

@media (max-width: 1200px) {{
    .pgrid {{ grid-template-columns: repeat(3, 1fr); }}
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .hero {{ grid-template-columns: 1fr; }}
}}
"""
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

# ==============================================================================
# KONEKSI DATABASE (DENGAN AUTO-EXPORT DWH UNTUK CLOUD DEPLOYMENT)
# ==============================================================================
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "awa123")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "dwh_adidas_uas")

DWH_EXPORT_DIR = os.path.join(BASE_DIR, "dwh_export")
os.makedirs(DWH_EXPORT_DIR, exist_ok=True)
SALES_CSV = os.path.join(DWH_EXPORT_DIR, "dwh_fact_sales_joined.csv")
AUDIT_CSV = os.path.join(DWH_EXPORT_DIR, "dwh_etl_audit_log.csv")


@st.cache_data
def load_data():
    try:
        engine = create_engine(f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
        query_sales = """
            SELECT
                f.total_sales_usd, f.total_sales_idr, f.operating_profit, f.operating_margin, f.units_sold,
                d.year, d.month_name,
                s.region, s.state, s.store_type,
                p.category, p.product_name,
                r.retailer_name,
                c.customer_gender, c.customer_age
            FROM fact_sales f
            JOIN dim_date d ON f.date_key = d.date_key
            JOIN dim_store s ON f.store_key = s.store_key
            JOIN dim_product p ON f.product_key = p.product_key
            JOIN dim_retailer r ON f.retailer_key = r.retailer_key
            JOIN dim_customer c ON f.customer_key = c.customer_key
        """
        df_sales = pd.read_sql(query_sales, engine)
        df_audit = pd.read_sql("SELECT * FROM etl_audit_log LIMIT 10", engine)
        df_sales.to_csv(SALES_CSV, index=False)
        df_audit.to_csv(AUDIT_CSV, index=False)
        return df_sales, df_audit
    except Exception:
        df_sales = pd.read_csv(SALES_CSV)
        df_audit = pd.read_csv(AUDIT_CSV)
        return df_sales, df_audit


df, df_audit = load_data()

US_STATE_ABBREV = {
    'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA',
    'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE', 'Florida': 'FL', 'Georgia': 'GA',
    'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA',
    'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD',
    'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS', 'Missouri': 'MO',
    'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH', 'New Jersey': 'NJ',
    'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH',
    'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC',
    'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT', 'Vermont': 'VT',
    'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY',
}


# ==============================================================================
# KOMPONEN UI
# ==============================================================================
def chart_head(title, sub=""):
    s = f'<div class="chart-sub">{sub}</div>' if sub else ""
    st.markdown(html(f'<div class="chart-title">{title}</div>{s}'), unsafe_allow_html=True)


def section(no, title, sub=""):
    st.markdown(html(
        f'<div class="sec"><span class="sec-no">{no}</span>'
        f'<span class="sec-title">{title}</span><span class="sec-sub">{sub}</span></div>'
    ), unsafe_allow_html=True)


def style_fig(fig, height=280, x_title="", y_title="", legend=False):
    fig.update_layout(
        template="plotly_white", height=height,
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="Inter, sans-serif", color=NAVY, size=12),
        margin=dict(l=6, r=10, t=8, b=6), showlegend=legend,
        xaxis=dict(title=x_title, showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED)),
        yaxis=dict(title=y_title, showgrid=True, gridcolor="#EEF4FA", zeroline=False, tickfont=dict(color=MUTED)),
        hoverlabel=dict(bgcolor=NAVY, font=dict(color=WHITE)),
    )
    return fig


def hero_block(crumb, title, desc, chips, insight_title, insights):
    chip_html = "".join(f'<span class="chip {"on" if on else ""}">{txt}</span>' for txt, on in chips)
    items = "".join(f'<div class="insight-item">{t}</div>' for t in insights)
    st.markdown(html(f"""
        <div class="hero">
            <div>
                <span class="hero-crumb">{crumb}</span>
                <div class="hero-title">{title}</div>
                <p class="hero-desc">{desc}</p>
                <div class="chips">{chip_html}</div>
            </div>
            <div class="insight-box">
                <div class="insight-head">{insight_title}</div>
                {items}
            </div>
        </div>
    """), unsafe_allow_html=True)


def kpi_grid(items):
    cells = "".join(
        f'<div class="kpi {"pist" if accent else ""}">'
        f'<div class="kpi-lbl">{lbl}</div>'
        f'<div class="kpi-v">{val}</div>'
        f'<div class="kpi-s">{sub}</div></div>'
        for lbl, val, sub, accent in items
    )
    st.markdown(html(f'<div class="kpi-grid">{cells}</div>'), unsafe_allow_html=True)


def product_grid(rows):
    cards = ""
    for r in rows:
        if r["img_uri"]:
            media = f'<img src="{r["img_uri"]}" alt="{r["name"]}">'
        else:
            media = f'<span class="mono">{r["mono"]}</span>'
        cards += f"""
            <div class="pcard {'top' if r['top'] else ''}">
                <div class="pimg" style="background:{r['bg']};">
                    {media}
                    <span class="prank">#{r['rank']}</span>
                    <span class="pshare">{r['share']:.1f}%</span>
                    <span class="ptag">{r['tag']}</span>
                </div>
                <div class="pbody">
                    <div class="pname">{r['name']}</div>
                    <div class="psub">{r['subtitle']}</div>
                    <div class="prev">${r['revenue']:,.0f}</div>
                    <div class="pbar"><div style="width:{min(r['share'] * 3, 100):.1f}%"></div></div>
                </div>
            </div>
        """
    st.markdown(html(f'<div class="pgrid">{cards}</div>'), unsafe_allow_html=True)


PLACEHOLDER_BG = [
    f"linear-gradient(135deg, {PISTACHIO} 0%, #DDE38F 100%)",
    f"linear-gradient(135deg, {FROST} 0%, #BFDAF2 100%)",
    f"linear-gradient(135deg, #DDE38F 0%, {PISTACHIO} 100%)",
    f"linear-gradient(135deg, #BFDAF2 0%, {ICED_DENIM} 100%)",
    f"linear-gradient(135deg, {ICED_DENIM} 0%, #9DC3E8 100%)",
    f"linear-gradient(135deg, #EEF4FA 0%, {FROST} 100%)",
]

# ==============================================================================
# SIDEBAR
# ==============================================================================
st.sidebar.markdown(html("""
    <div class="sb-brand">
        <div class="sb-logo">ADI<span>METRICS</span></div>
        <div class="sb-tag">Adidas US Retail Intelligence</div>
    </div>
"""), unsafe_allow_html=True)

menu_items = [
    ("Overview", "Ringkasan Utama"),
    ("Sales & Geo", "Peta & Wilayah"),
    ("Product & Customer", "Produk & Pembeli"),
    ("Data Governance", "Tata Kelola DWH"),
]
for key, label in menu_items:
    btn_type = "primary" if st.session_state.nav_page == key else "secondary"
    if st.sidebar.button(label, key=f"nav_{key}", type=btn_type, use_container_width=True):
        st.session_state.nav_page = key
        st.rerun()

st.sidebar.markdown('<div class="sb-section">Filter Segmen</div>', unsafe_allow_html=True)
chosen_channel = st.sidebar.selectbox("Channel Belanja", ["Semua Channel"] + sorted(df["store_type"].unique()))
chosen_gender = st.sidebar.selectbox("Gender Pelanggan", ["Semua Gender"] + sorted(df["customer_gender"].unique()))

st.sidebar.markdown(html("""
    <div class="sb-author">
        <div class="k">Disusun oleh</div>
        <div class="n">Nazwa Amanda</div>
        <div class="m">2410817320015 · TI ULM</div>
    </div>
"""), unsafe_allow_html=True)

# ==============================================================================
# UNIFIED FILTER TOOLBAR (DROPDOWN RAPI SEJAJAR DALAM 1 PANEL)
# ==============================================================================
with st.container(border=True):
    tb1, tb2, tb3 = st.columns([1.2, 1.4, 1.0], vertical_alignment="bottom")
    with tb1:
        st.markdown('<div class="toolbar-lbl">Periode Tahun</div>', unsafe_allow_html=True)
        sel_year = st.selectbox(
            "Periode Tahun",
            options=["Semua Tahun", "2020", "2021"],
            label_visibility="collapsed",
        )

    with tb2:
        st.markdown('<div class="toolbar-lbl">Cakupan Wilayah (US Region)</div>', unsafe_allow_html=True)
        sel_region = st.selectbox(
            "Cakupan Wilayah (US Region)",
            options=["Semua Wilayah"] + sorted(df["region"].unique()),
            label_visibility="collapsed",
        )

    with tb3:
        st.markdown('<div class="toolbar-lbl">Filter Aktif</div>', unsafe_allow_html=True)
        yr_short = "Semua" if sel_year == "Semua Tahun" else sel_year
        rg_short = "Semua" if sel_region == "Semua Wilayah" else sel_region
        st.markdown(html(
            f'<div class="toolbar-badge"><span class="toolbar-dot"></span>'
            f'{yr_short} · {rg_short}</div>'
        ), unsafe_allow_html=True)

st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

# ==============================================================================
# TERAPKAN FILTER
# ==============================================================================
filtered_df = df.copy()
if sel_year != "Semua Tahun":
    filtered_df = filtered_df[filtered_df["year"] == int(sel_year)]
if sel_region != "Semua Wilayah":
    filtered_df = filtered_df[filtered_df["region"] == sel_region]
if chosen_channel != "Semua Channel":
    filtered_df = filtered_df[filtered_df["store_type"] == chosen_channel]
if chosen_gender != "Semua Gender":
    filtered_df = filtered_df[filtered_df["customer_gender"] == chosen_gender]

# ==============================================================================
# METRIK
# ==============================================================================
total_usd = filtered_df["total_sales_usd"].sum()
total_idr = filtered_df["total_sales_idr"].sum() / 1e9
total_profit = filtered_df["operating_profit"].sum()
avg_margin = (total_profit / total_usd * 100) if total_usd > 0 else 0
total_units = filtered_df["units_sold"].sum()

label_periode = f"Tahun {sel_year}" if sel_year != "Semua Tahun" else "2020 – 2021"
label_region = "Semua Wilayah US" if sel_region == "Semua Wilayah" else f"Wilayah {sel_region}"

top_prod_series = filtered_df.groupby("product_name")["total_sales_usd"].sum().sort_values(ascending=False)
top_prod_name = top_prod_series.index[0] if len(top_prod_series) else "-"
top_prod_pct = (top_prod_series.iloc[0] / total_usd * 100) if total_usd > 0 and len(top_prod_series) else 0

top_ret_series = filtered_df.groupby("retailer_name")["total_sales_usd"].sum().sort_values(ascending=False)
top_ret_name = top_ret_series.index[0] if len(top_ret_series) else "-"

chips_base = [(label_periode, True), (label_region, False)]
if chosen_channel != "Semua Channel":
    chips_base.append((chosen_channel, False))
if chosen_gender != "Semua Gender":
    chips_base.append((chosen_gender, False))

page = st.session_state.nav_page

# ==============================================================================
# HALAMAN 1: OVERVIEW
# ==============================================================================
if page == "Overview":
    hero_block(
        crumb="Overview",
        title="Dashboard Analitik Penjualan & Tata Kelola Data Adidas US",
        desc="Mengevaluasi omzet (USD & IDR), margin keuntungan, kontribusi 6 lini produk, dan kinerja mitra retailer berbasis PostgreSQL Data Warehouse.",
        chips=chips_base,
        insight_title=f"Insight Utama · {label_periode}",
        insights=[
            f"Produk terlaris: <b>{top_prod_name}</b> dengan kontribusi <b>{top_prod_pct:.1f}%</b> dari total pendapatan.",
            f"Mitra omzet tertinggi: <b>{top_ret_name}</b>. Rata-rata margin laba <b>{avg_margin:.1f}%</b>.",
        ],
    )

    kpi_grid([
        ("Total Pendapatan", f"${total_usd:,.0f}", f"{len(filtered_df):,} transaksi valid", False),
        ("Konversi Rupiah", f"Rp {total_idr:,.2f} M", "Kurs ExchangeRate-API", True),
        ("Laba Operasional", f"${total_profit:,.0f}", f"Margin keuntungan {avg_margin:.1f}%", False),
        ("Unit Terjual", f"{total_units:,.0f}", f"{filtered_df['state'].nunique()} negara bagian · {filtered_df['retailer_name'].nunique()} retailer", True),
    ])

    section("01", "Katalog & Kontribusi 6 Lini Produk", label_periode)
    prod_rank = (
        filtered_df.groupby("product_name")["total_sales_usd"].sum()
        .reset_index().sort_values("total_sales_usd", ascending=False).reset_index(drop=True)
    )
    rows = []
    for idx, row in prod_rank.iterrows():
        pname = row["product_name"]
        meta = ADIDAS_PRODUCTS.get(pname, {})
        share = (row["total_sales_usd"] / total_usd * 100) if total_usd > 0 else 0
        rows.append(dict(
            rank=idx + 1, name=pname, subtitle=meta.get("subtitle", ""),
            tag=meta.get("tag", "Adidas"),
            revenue=row["total_sales_usd"], share=share,
            img_uri=product_image(pname),
            mono=meta.get("mono", "--"), bg=PLACEHOLDER_BG[idx % len(PLACEHOLDER_BG)],
            top=(idx == 0),
        ))
    product_grid(rows)

    section("02", "Tren & Mitra Retailer", "Revenue dalam USD")
    r1c1, r1c2 = st.columns([1.35, 1])
    with r1c1:
        with st.container(border=True):
            chart_head("Tren Penjualan Bulanan", label_periode)
            month_order = ["January", "February", "March", "April", "May", "June",
                           "July", "August", "September", "October", "November", "December"]
            monthly = filtered_df.groupby("month_name")["total_sales_usd"].sum().reset_index()
            monthly["month_name"] = pd.Categorical(monthly["month_name"], categories=month_order, ordered=True)
            monthly = monthly.sort_values("month_name")
            fig_trend = px.area(monthly, x="month_name", y="total_sales_usd")
            fig_trend.update_traces(
                line=dict(width=2.5, color=ICED_DENIM),
                fillcolor="rgba(87,152,215,0.14)",
                mode="lines+markers",
                marker=dict(size=7, color=NAVY, line=dict(width=2, color=WHITE)),
                hovertemplate="<b>%{x}</b><br>$%{y:,.0f}<extra></extra>",
            )
            st.plotly_chart(style_fig(fig_trend, 280, y_title="Revenue (USD)"),
                            use_container_width=True, config={"displayModeBar": False})

    with r1c2:
        with st.container(border=True):
            chart_head("Pendapatan per Mitra Retailer", label_periode)
            ret_df = filtered_df.groupby("retailer_name")["total_sales_usd"].sum().reset_index().sort_values("total_sales_usd")
            fig_ret = px.bar(ret_df, y="retailer_name", x="total_sales_usd", orientation="h", text_auto=".2s")
            fig_ret.update_traces(
                marker_color=PISTACHIO, marker_line_width=0, textposition="outside",
                hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>",
            )
            fig_ret.update_xaxes(range=[0, ret_df["total_sales_usd"].max() * 1.25] if len(ret_df) else [0, 1])
            st.plotly_chart(style_fig(fig_ret, 280, x_title="Revenue (USD)"),
                            use_container_width=True, config={"displayModeBar": False})

# ==============================================================================
# HALAMAN 2: SALES & GEO
# ==============================================================================
elif page == "Sales & Geo":
    state_df = filtered_df.groupby("state")[["total_sales_usd", "operating_profit"]].sum().reset_index()
    state_df["code"] = state_df["state"].map(US_STATE_ABBREV)
    top_state_name = state_df.sort_values("total_sales_usd", ascending=False).iloc[0]["state"] if len(state_df) else "-"

    hero_block(
        crumb="Sales & Geo",
        title="Peta Sebaran Penjualan & Kinerja Wilayah Amerika Serikat",
        desc="Memetakan konsentrasi pendapatan di 50 negara bagian AS serta perbandingan omzet, laba, dan volume unit terjual antar wilayah.",
        chips=chips_base,
        insight_title=f"Insight Geografis · {label_periode}",
        insights=[
            f"Negara bagian dengan kontribusi tertinggi: <b>{top_state_name}</b>.",
            "Wilayah <b>West</b> dan <b>Northeast</b> menjadi pusat pasar utama produk ritel Adidas di AS.",
        ],
    )

    section("01", "Sebaran Revenue per Negara Bagian", label_periode)
    m1, m2 = st.columns([1.45, 1])
    with m1:
        with st.container(border=True):
            chart_head("Peta Choropleth Pendapatan", "Intensitas warna = total revenue per negara bagian")
            fig_map = px.choropleth(
                state_df, locations="code", locationmode="USA-states",
                color="total_sales_usd", hover_name="state",
                hover_data={"code": False, "total_sales_usd": ":$,.0f", "operating_profit": ":$,.0f"},
                scope="usa",
                color_continuous_scale=[FROST, ICED_DENIM, NAVY],
            )
            fig_map.update_layout(
                height=360, margin=dict(l=0, r=0, t=0, b=0),
                paper_bgcolor=WHITE, plot_bgcolor=WHITE,
                geo=dict(bgcolor=WHITE, lakecolor=WHITE),
                coloraxis_colorbar=dict(title="Revenue ($)", thickness=12),
            )
            st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})

    with m2:
        with st.container(border=True):
            chart_head("Top 10 Negara Bagian", "Berdasarkan total revenue")
            top_states = state_df.sort_values("total_sales_usd", ascending=True).tail(10)
            fig_st = px.bar(top_states, y="state", x="total_sales_usd", orientation="h")
            fig_st.update_traces(marker_color=ICED_DENIM, marker_line_width=0,
                                 hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>")
            st.plotly_chart(style_fig(fig_st, 360, x_title="Revenue (USD)"),
                            use_container_width=True, config={"displayModeBar": False})

    section("02", "Kinerja Finansial & Volume Unit per Wilayah", "Analisis regional")
    rg1, rg2 = st.columns(2)
    with rg1:
        with st.container(border=True):
            chart_head("Perbandingan Omzet dan Laba", "Revenue dan operating profit tiap wilayah")
            reg_df = filtered_df.groupby("region")[["total_sales_usd", "operating_profit"]].sum().reset_index()
            reg_df = reg_df.rename(columns={"total_sales_usd": "Revenue", "operating_profit": "Operating Profit"})
            fig_reg = px.bar(
                reg_df, x="region", y=["Revenue", "Operating Profit"], barmode="group",
                color_discrete_map={"Revenue": ICED_DENIM, "Operating Profit": PISTACHIO},
            )
            fig_reg.update_layout(legend=dict(orientation="h", y=1.12, x=0, title=""))
            st.plotly_chart(style_fig(fig_reg, 280, x_title="Wilayah", y_title="Nilai (USD)", legend=True),
                            use_container_width=True, config={"displayModeBar": False})

    with rg2:
        with st.container(border=True):
            chart_head("Volume Unit Terjual per Wilayah", "Dipisah berdasarkan channel belanja")
            unit_df = filtered_df.groupby(["region", "store_type"])["units_sold"].sum().reset_index()
            fig_unit = px.bar(
                unit_df, x="region", y="units_sold", color="store_type", barmode="stack",
                color_discrete_sequence=[NAVY, ICED_DENIM, PISTACHIO],
            )
            fig_unit.update_layout(legend=dict(title="", orientation="h", y=1.12, x=0))
            st.plotly_chart(style_fig(fig_unit, 280, x_title="Wilayah", y_title="Unit Terjual", legend=True),
                            use_container_width=True, config={"displayModeBar": False})

# ==============================================================================
# HALAMAN 3: PRODUCT & CUSTOMER (REVISI VISUALISASI AGAR LEBIH INFORMATIF)
# ==============================================================================
elif page == "Product & Customer":
    hero_block(
        crumb="Product & Customer",
        title="Analisis Portofolio Produk & Segmentasi Pelanggan",
        desc="Menguraikan kontribusi tiap lini produk di berbagai channel belanja (In-store, Online, Outlet) serta preferensi gender dan kelompok usia pembeli.",
        chips=chips_base,
        insight_title="Insight Produk & Pelanggan",
        insights=[
            "Kategori <b>Footwear</b> mendominasi total omzet dibandingkan lini Apparel di seluruh saluran.",
            "Segmen usia produktif <b>25–44 tahun</b> menjadi kontributor terbesar transaksi ritel.",
        ],
    )

    section("01", "Komposisi Produk & Ringkasan Kinerja", "Diurutkan dari revenue tertinggi")
    lp, rp = st.columns([1.08, 1])
    with lp:
        with st.container(border=True):
            chart_head("Kontribusi Lini Produk per Channel Belanja", "Perbandingan omzet In-store, Online, dan Outlet")
            prod_ch_df = (
                filtered_df.groupby(["product_name", "store_type"])["total_sales_usd"]
                .sum()
                .reset_index()
            )
            prod_order = (
                filtered_df.groupby("product_name")["total_sales_usd"]
                .sum()
                .sort_values(ascending=True)
                .index.tolist()
            )
            fig_prod_ch = px.bar(
                prod_ch_df,
                y="product_name",
                x="total_sales_usd",
                color="store_type",
                orientation="h",
                barmode="stack",
                category_orders={"product_name": prod_order},
                color_discrete_sequence=[NAVY, ICED_DENIM, PISTACHIO],
            )
            fig_prod_ch.update_traces(
                hovertemplate="<b>%{y}</b><br>Channel: %{fullData.name}<br>Revenue: $%{x:,.0f}<extra></extra>"
            )
            fig_prod_ch.update_layout(legend=dict(title="", orientation="h", y=1.12, x=0))
            st.plotly_chart(style_fig(fig_prod_ch, 330, x_title="Total Revenue (USD)", legend=True),
                            use_container_width=True, config={"displayModeBar": False})

    with rp:
        with st.container(border=True):
            chart_head("Ringkasan Kinerja 6 Lini Produk", "Revenue, profit, dan unit terjual")
            prod_tbl = filtered_df.groupby(["category", "product_name"]).agg(
                Kategori=("category", "first"),
                Lini_Produk=("product_name", "first"),
                Revenue=("total_sales_usd", "sum"),
                Profit=("operating_profit", "sum"),
                Unit=("units_sold", "sum"),
            ).reset_index(drop=True).sort_values("Revenue", ascending=False)
            prod_tbl = prod_tbl.rename(columns={"Lini_Produk": "Lini Produk"})
            prod_tbl["Revenue"] = prod_tbl["Revenue"].map("${:,.0f}".format)
            prod_tbl["Profit"] = prod_tbl["Profit"].map("${:,.0f}".format)
            prod_tbl["Unit"] = prod_tbl["Unit"].map("{:,.0f}".format)
            st.dataframe(prod_tbl, use_container_width=True, hide_index=True, height=340)

    section("02", "Segmentasi Pelanggan", "Preferensi gender dan kelompok usia pembeli")
    g1, g2 = st.columns(2)
    with g1:
        with st.container(border=True):
            chart_head("Belanja per Gender & Lini Produk", "Total revenue berdasarkan gender pembeli")
            gen_df = filtered_df.groupby(["customer_gender", "product_name"])["total_sales_usd"].sum().reset_index()
            fig_gen = px.bar(
                gen_df, x="customer_gender", y="total_sales_usd", color="product_name", barmode="group",
                color_discrete_sequence=CHART_SEQ,
            )
            fig_gen.update_traces(
                hovertemplate="<b>%{x}</b><br>%{fullData.name}: $%{y:,.0f}<extra></extra>"
            )
            fig_gen.update_layout(legend=dict(title="", font=dict(size=10)))
            st.plotly_chart(style_fig(fig_gen, 300, x_title="Gender", y_title="Revenue (USD)", legend=True),
                            use_container_width=True, config={"displayModeBar": False})

    with g2:
        with st.container(border=True):
            chart_head("Distribusi Kelompok Usia Pelanggan", "Total revenue per rentang usia & channel belanja")
            age_df = filtered_df.copy()
            bins = [17, 24, 34, 44, 54, 100]
            labels_age = ["18–24 Thn", "25–34 Thn", "35–44 Thn", "45–54 Thn", "55+ Thn"]
            age_df["age_group"] = pd.cut(age_df["customer_age"], bins=bins, labels=labels_age)
            age_grp = (
                age_df.groupby(["age_group", "store_type"], observed=False)["total_sales_usd"]
                .sum()
                .reset_index()
            )
            fig_age = px.bar(
                age_grp,
                x="age_group",
                y="total_sales_usd",
                color="store_type",
                barmode="group",
                color_discrete_sequence=[NAVY, ICED_DENIM, PISTACHIO],
            )
            fig_age.update_traces(
                hovertemplate="<b>Usia %{x}</b><br>Channel: %{fullData.name}<br>Revenue: $%{y:,.0f}<extra></extra>"
            )
            fig_age.update_layout(legend=dict(title="", orientation="h", y=1.12, x=0))
            st.plotly_chart(style_fig(fig_age, 300, x_title="Kelompok Usia", y_title="Revenue (USD)", legend=True),
                            use_container_width=True, config={"displayModeBar": False})

# ==============================================================================
# HALAMAN 4: DATA GOVERNANCE (DILENGKAPI DATA DICTIONARY / KAMUS DATA)
# ==============================================================================
elif page == "Data Governance":
    hero_block(
        crumb="DAMA-DMBOK2 & ETL Audit Trail",
        title="Tata Kelola Data Warehouse, Kamus Data & Audit ETL",
        desc="Dokumentasi penerapan DAMA-DMBOK2 meliputi pembersihan otomatis 3.886 anomali kalkulasi, pemodelan Galaxy Schema, kamus data metadata, keamanan RBAC, dan log audit ETL.",
        chips=[("Galaxy Schema", False), ("Data Dictionary", False), ("RBAC", False), ("ETL Audit", True)],
        insight_title="Status Kepatuhan & Evaluasi DGMA",
        insights=[
            "Seluruh <b>9.648 baris data</b> lolos rekonsiliasi 100% dari sumber mentah ke PostgreSQL.",
            "Skor evaluasi DAMA-DMBOK2 Sesi 2 mencapai <b>5,00 / 5,00 (Level 5 – Optimized)</b>.",
        ],
    )

    kpi_grid([
        ("Data Completeness", "100.0%", "0 missing value di DWH", False),
        ("Anomali Diperbaiki", "3,886", "Sales & profit direkalkulasi", True),
        ("Rekonsiliasi Data", f"{len(df):,}", "100% match Excel ke DWH", False),
        ("Maturity Score", "5.00 / 5", "Level 5 · Optimized (Sesi 2)", True),
    ])

    section("01", "Pilar Tata Kelola DAMA-DMBOK2", "Implementasi teknis & kontrol kualitas")
    with st.container(border=True):
        chart_head("Matriks Implementasi Pilar DAMA-DMBOK2", "Pemetaan arsitektur, kualitas data, metadata, dan keamanan")
        gov_matrix = pd.DataFrame({
            "Pilar Governance": [
                "Data Architecture",
                "Data Integration & Interoperability",
                "Data Quality Management",
                "Metadata & Lineage",
                "Data Security (RBAC)",
            ],
            "Implementasi Teknis pada ADIMETRICS": [
                "Galaxy Schema PostgreSQL (3 tabel fakta + 6 tabel dimensi)",
                "Integrasi transaksi Excel dengan kurs harian ExchangeRate-API",
                "Pembersihan otomatis 3.886 inkonsistensi kalkulasi skala 10x",
                "Kamus Data (Data Dictionary) & pencatatan otomatis ke etl_audit_log",
                "Pemisahan hak akses admin_bi vs analyst_bi serta isolasi kredensial .env",
            ],
            "Status": ["Verified", "Verified", "Verified", "Active", "Enforced"],
        })
        st.dataframe(gov_matrix, use_container_width=True, hide_index=True)

    section("02", "Kamus Data (Data Dictionary) & Definisi Metrik", "Standar metadata tabel fakta & dimensi")
    with st.container(border=True):
        chart_head("Data Dictionary Skema DWH ADIMETRICS", "Definisi teknis kolom utama, sumber data, dan aturan bisnis")
        data_dict = pd.DataFrame({
            "Nama Atribut / Metrik": [
                "total_sales_usd",
                "total_sales_idr",
                "operating_profit",
                "operating_margin",
                "units_sold",
                "store_type",
                "product_name",
                "region & state",
                "customer_age & gender",
            ],
            "Tabel DWH": [
                "fact_sales",
                "fact_sales",
                "fact_sales",
                "fact_sales",
                "fact_sales",
                "dim_store",
                "dim_product",
                "dim_store",
                "dim_customer",
            ],
            "Tipe Data": [
                "NUMERIC(14,2)",
                "NUMERIC(18,2)",
                "NUMERIC(14,2)",
                "NUMERIC(5,4)",
                "INTEGER",
                "VARCHAR(30)",
                "VARCHAR(100)",
                "VARCHAR(100)",
                "INT / VARCHAR(20)",
            ],
            "Definisi & Aturan Transformasi ETL": [
                "Nilai penjualan kotor dalam USD (Price per Unit × Units Sold; 3.886 anomali skala 10x telah dikoreksi).",
                "Konversi nilai penjualan ke Rupiah berdasarkan kurs harian real-time ExchangeRate-API saat siklus ETL.",
                "Laba operasional bersih (Total Sales USD × Operating Margin) yang telah diverifikasi konsistensinya.",
                "Persentase margin keuntungan operasional terhadap total pendapatan penjualan.",
                "Jumlah unit produk Adidas yang terjual pada setiap transaksi.",
                "Saluran distribusi penjualan ritel terstandar (In-store, Online, Outlet).",
                "Klasifikasi 6 lini produk utama Adidas pada kategori Footwear dan Apparel.",
                "Hierarki geografis pasar Amerika Serikat mencakup 5 wilayah (Region) dan 50 negara bagian (State).",
                "Atribut demografi pelanggan (rentang usia 18–70 tahun dan gender Male/Female) untuk analisis segmentasi.",
            ],
        })
        st.dataframe(data_dict, use_container_width=True, hide_index=True)

    section("03", "Log Eksekusi Pipeline ETL", "Real-time dari etl_audit_log")
    with st.container(border=True):
        st.dataframe(df_audit, use_container_width=True, hide_index=True)