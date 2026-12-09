
from pathlib import Path
import json
import glob

import pandas as pd
import streamlit as st
import plotly.express as px

# =========================================================
# KONFIGURASI DASHBOARD
# =========================================================

ROOT = Path(__file__).resolve().parent
PRED_DIR = ROOT / "data" / "processed" / "predictions_csv"
INV_DIR = ROOT / "data" / "processed" / "invoices_csv"
META = ROOT / "artifacts" / "metadata.json"

st.set_page_config(
    page_title="Retail Analytics | Intelligence",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# DESAIN FUTURISTIC / GLASSMORPHISM
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg: #070b18;
    --panel: rgba(20, 30, 55, 0.72);
    --panel2: rgba(25, 38, 68, 0.72);
    --cyan: #35ddff;
    --purple: #a875ff;
    --blue: #477dff;
    --text: #f1f5ff;
    --muted: #8d9bb8;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 12% 5%, rgba(42, 95, 190, .18), transparent 35%),
        radial-gradient(ellipse at 88% 10%, rgba(139, 67, 230, .15), transparent 32%),
        radial-gradient(ellipse at 70% 90%, rgba(0, 199, 255, .08), transparent 35%),
        var(--bg);
    color: var(--text);
}

/* Hilangkan elemen Streamlit yang mengganggu */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: rgba(7, 11, 24, .8);
}

/* Area utama */
.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101a30 0%, #0a1020 100%);
    border-right: 1px solid rgba(115, 160, 255, .16);
}

section[data-testid="stSidebar"] * {
    color: #e8efff;
}

section[data-testid="stSidebar"] [data-testid="stMultiSelect"] > div,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] > div {
    background: rgba(31, 47, 78, .75);
    border: 1px solid rgba(103, 154, 255, .2);
    border-radius: 10px;
}

/* Judul dan teks */
h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #f4f7ff !important;
    letter-spacing: -.5px;
}

p, label {
    color: #aab8d3;
}

/* Hero */
.hero {
    position: relative;
    overflow: hidden;
    padding: 34px 38px;
    border-radius: 24px;
    background:
        radial-gradient(circle at 90% 15%, rgba(177, 118, 255, .35), transparent 28%),
        linear-gradient(115deg, rgba(20, 75, 135, .9), rgba(53, 39, 111, .9));
    border: 1px solid rgba(130, 180, 255, .3);
    box-shadow: 0 15px 55px rgba(0, 0, 0, .25),
                inset 0 1px 0 rgba(255,255,255,.12);
    margin-bottom: 30px;
}

.hero-label {
    color: #76eaff;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 3px;
    margin-bottom: 12px;
}

.hero h1 {
    font-size: 32px !important;
    font-weight: 800;
    margin: 0 0 10px 0;
}

.hero p {
    font-size: 14px;
    color: #d1ddf5;
    margin: 0;
}

.hero-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 22px;
}

.hero-tags span {
    padding: 6px 12px;
    border-radius: 30px;
    background: rgba(255,255,255,.10);
    border: 1px solid rgba(255,255,255,.16);
    color: #dceaff;
    font-size: 10px;
    font-weight: 700;
}

/* KPI Cards */
.kpi-card {
    min-height: 142px;
    padding: 21px;
    border-radius: 18px;
    background: linear-gradient(145deg, rgba(26, 43, 72, .94), rgba(14, 25, 45, .94));
    border: 1px solid rgba(115, 158, 232, .2);
    box-shadow: 0 12px 30px rgba(0,0,0,.18),
                inset 0 1px 0 rgba(255,255,255,.06);
    transition: all .25s ease;
}

.kpi-card:hover {
    transform: translateY(-5px);
    border-color: rgba(53, 221, 255, .65);
    box-shadow: 0 12px 35px rgba(53, 221, 255, .12);
}

.kpi-icon {
    font-size: 22px;
    margin-bottom: 13px;
}

.kpi-title {
    font-size: 11px;
    color: #9aaccd;
    margin-bottom: 7px;
}

.kpi-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -.5px;
}

.kpi-note {
    font-size: 10px;
    color: #7186aa;
    margin-top: 8px;
}

/* Section */
.section-head {
    display: flex;
    align-items: center;
    gap: 11px;
    margin-top: 35px;
    margin-bottom: 5px;
}

.section-head .symbol {
    width: 34px;
    height: 34px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 10px;
    background: linear-gradient(135deg, rgba(53,221,255,.2), rgba(168,117,255,.2));
    border: 1px solid rgba(100, 170, 255, .25);
    font-size: 17px;
}

.section-sub {
    color: #8293b3;
    font-size: 12px;
    margin-bottom: 18px;
}

/* Panel */
.panel {
    padding: 20px;
    border-radius: 18px;
    background: linear-gradient(145deg, rgba(21, 34, 59, .75), rgba(12, 20, 38, .8));
    border: 1px solid rgba(115, 158, 232, .18);
    box-shadow: 0 10px 30px rgba(0,0,0,.15);
}

/* Buttons */
.stButton > button {
    width: 100%;
    border: none;
    border-radius: 10px;
    padding: 11px 18px;
    color: white;
    font-weight: 700;
    background: linear-gradient(100deg, #287dff, #8749f5);
    box-shadow: 0 5px 18px rgba(75, 103, 255, .24);
    transition: all .2s ease;
}

.stButton > button:hover {
    border: none;
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(87, 122, 255, .4);
    color: white;
}

/* Input */
.stTextInput input, .stNumberInput input {
    background: rgba(25, 39, 66, .9) !important;
    color: white !important;
    border: 1px solid rgba(112, 155, 230, .25) !important;
    border-radius: 10px !important;
}

/* Select */
.stSelectbox div[data-baseweb="select"] > div {
    background: rgba(25, 39, 66, .9);
    border-color: rgba(112, 155, 230, .25);
    border-radius: 10px;
}

/* Tabel */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(112, 155, 230, .2);
    border-radius: 12px;
    overflow: hidden;
}

/* Divider */
hr {
    border-color: rgba(130, 160, 220, .16);
    margin: 30px 0;
}

/* Footer */
.footer {
    text-align: center;
    padding: 30px 10px;
    color: #7183a5;
    font-size: 11px;
    line-height: 2;
}

.footer strong {
    color: #55dfff;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# FUNGSI BACA DATA
# =========================================================

def read_spark_csv(folder):
    files = glob.glob(str(folder / "part-*.csv"))

    if not files:
        return pd.DataFrame()

    frames = [pd.read_csv(file) for file in files]
    return pd.concat(frames, ignore_index=True)


@st.cache_data
def load_data():
    pred = read_spark_csv(PRED_DIR)
    inv = read_spark_csv(INV_DIR)

    meta = {}
    if META.exists():
        with open(META, "r", encoding="utf-8") as file:
            meta = json.load(file)

    numeric_columns = [
        "InvoiceRevenue", "TotalQuantity", "UniqueProducts",
        "AverageUnitPrice", "HighValueProbability", "Month"
    ]

    for df in (pred, inv):
        if not df.empty:
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")

    # Membuat kolom Month jika belum tersedia
    for df in (pred, inv):
        if not df.empty and "Month" not in df.columns:
            if "InvoiceDateStr" in df.columns:
                dates = pd.to_datetime(
                    df["InvoiceDateStr"], errors="coerce"
                )
                df["Month"] = dates.dt.month

    return pred, inv, meta


# =========================================================
# MEMUAT DATA
# =========================================================

pred, inv, meta = load_data()

st.sidebar.markdown("""
<div style="padding:15px 5px 25px 5px;">
    <div style="font-size:34px;">📊</div>
    <div style="font-size:20px;font-weight:800;color:white;">
        Retail Analytics
    </div>
    <div style="font-size:11px;color:#8296bb;">
        BUSINESS INTELLIGENCE PLATFORM
    </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("## ⚙️ Filter Dashboard")

if pred.empty or inv.empty:
    st.error("Data hasil pipeline belum ditemukan.")
    st.info(
        "Pastikan pipeline proyek lama sudah dijalankan dan folder "
        "predictions_csv serta invoices_csv berisi file part-*.csv."
    )
    st.code(
        "python pipeline.py\nstreamlit run app.py",
        language="powershell"
    )
    st.stop()

# =========================================================
# FILTER
# =========================================================

countries = sorted(inv["Country"].dropna().unique().tolist())

selected_countries = st.sidebar.multiselect(
    "🌍 Pilih Negara",
    countries,
    default=countries
)

months = sorted(
    inv["Month"].dropna().astype(int).unique().tolist()
)

selected_months = st.sidebar.multiselect(
    "📅 Pilih Bulan",
    months,
    default=months,
    format_func=lambda x: f"Bulan {x}"
)

prediction_options = [
    "Semua", "Potensi Tinggi", "Potensi Rendah"
]

selected_prediction = st.sidebar.selectbox(
    "🎯 Kategori Prediksi",
    prediction_options
)

st.sidebar.markdown("---")
st.sidebar.markdown("""
<div style="font-size:11px;color:#7186aa;line-height:1.8;">
    <b>RETAIL CUSTOMER ANALYTICS</b><br>
    Powered by Apache Spark<br>
    Python • Streamlit • Plotly<br><br>
    Machine Learning Dashboard
</div>
""", unsafe_allow_html=True)

filtered_inv = inv[
    inv["Country"].isin(selected_countries)
    & inv["Month"].isin(selected_months)
].copy()

filtered_pred = pred[
    pred["Country"].isin(selected_countries)
].copy()

if selected_prediction != "Semua":
    filtered_pred = filtered_pred[
        filtered_pred["PredictionLabel"] == selected_prediction
    ]

# =========================================================
# HERO HEADER
# =========================================================

st.markdown("""
<div class="hero">
    <div class="hero-label">BIG DATA & ANALYTICS PROJECT</div>
    <h1>📊 Retail Customer & Transaction Analytics</h1>
    <p>
        Memahami performa penjualan, pola transaksi, dan prediksi
        potensi transaksi menggunakan Apache Spark dan Machine Learning.
    </p>
    <div class="hero-tags">
        <span>⚡ APACHE SPARK</span>
        <span>✦ RANDOM FOREST</span>
        <span>◈ BUSINESS INTELLIGENCE</span>
        <span>◉ DATA ANALYTICS</span>
    </div>
</div>
""", unsafe_allow_html=True)


# =========================================================
# KPI
# =========================================================

total_revenue = filtered_inv["InvoiceRevenue"].sum()
total_invoices = len(filtered_inv)

avg_revenue = (
    filtered_inv["InvoiceRevenue"].mean()
    if total_invoices else 0
)

high_share = (
    filtered_pred["PredictionLabel"]
    .eq("Potensi Tinggi").mean() * 100
    if len(filtered_pred) else 0
)

def kpi_card(icon, title, value, note):
    return f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-title">{title}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-note">{note}</div>
    </div>
    """

st.markdown("""
<div class="section-head">
    <div class="symbol">⚡</div>
    <h3 style="margin:0;">Ringkasan Performa</h3>
</div>
<div class="section-sub">
    Gambaran umum transaksi berdasarkan filter yang dipilih.
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)

with k1:
    st.markdown(kpi_card(
        "💰", "Total Penjualan",
        f"£{total_revenue:,.2f}",
        "Akumulasi nilai transaksi"
    ), unsafe_allow_html=True)

with k2:
    st.markdown(kpi_card(
        "🧾", "Jumlah Invoice",
        f"{total_invoices:,}",
        "Total transaksi tercatat"
    ), unsafe_allow_html=True)

with k3:
    st.markdown(kpi_card(
        "📈", "Rata-rata Nilai Invoice",
        f"£{avg_revenue:,.2f}",
        "Nilai rata-rata transaksi"
    ), unsafe_allow_html=True)

with k4:
    st.markdown(kpi_card(
        "🎯", "Prediksi Potensi Tinggi",
        f"{high_share:.1f}%",
        "Berdasarkan hasil model"
    ), unsafe_allow_html=True)


# =========================================================
# TEMA GRAFIK
# =========================================================

def style_chart(fig, height=370):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans",
            color="#aebbd5",
            size=11
        ),
        margin=dict(l=15, r=15, t=45, b=15),
        title=dict(
            font=dict(
                family="Space Grotesk",
                size=15,
                color="#f3f6ff"
            ),
            x=0.02
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            color="#94a6c7"
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(135,160,210,.12)",
            zeroline=False,
            color="#94a6c7"
        ),
        hoverlabel=dict(
            bgcolor="#172541",
            font_color="white",
            bordercolor="#35ddff"
        )
    )
    return fig


# =========================================================
# ANALISIS PENJUALAN
# =========================================================

st.markdown("---")
st.markdown("""
<div class="section-head">
    <div class="symbol">📊</div>
    <h3 style="margin:0;">Analisis Penjualan</h3>
</div>
<div class="section-sub">
    Distribusi geografis dan perkembangan penjualan dari waktu ke waktu.
</div>
""", unsafe_allow_html=True)

left, right = st.columns(2, gap="large")

with left:
    by_country = (
        filtered_inv.groupby("Country", as_index=False)["InvoiceRevenue"]
        .sum()
        .sort_values("InvoiceRevenue", ascending=True)
        .tail(12)
    )

    fig_country = px.bar(
        by_country,
        x="InvoiceRevenue",
        y="Country",
        orientation="h",
        title="🌍 12 Negara dengan Penjualan Tertinggi",
        labels={
            "InvoiceRevenue": "Penjualan (£)",
            "Country": "Negara"
        },
        text_auto=".2s",
        color="InvoiceRevenue",
        color_continuous_scale=["#2852a5", "#35ddff"]
    )

    fig_country.update_layout(coloraxis_showscale=False)
    fig_country.update_traces(
        textposition="outside",
        marker_line_width=0
    )
    style_chart(fig_country, 400)
    st.plotly_chart(fig_country, use_container_width=True)

with right:
    by_month = (
        filtered_inv.groupby("Month", as_index=False)["InvoiceRevenue"]
        .sum()
        .sort_values("Month")
    )

    fig_month = px.area(
        by_month,
        x="Month",
        y="InvoiceRevenue",
        title="📈 Tren Penjualan Bulanan",
        labels={
            "Month": "Bulan",
            "InvoiceRevenue": "Penjualan (£)"
        },
        markers=True
    )

    fig_month.update_traces(
        line=dict(color="#35ddff", width=3),
        marker=dict(
            color="#a875ff",
            size=8,
            line=dict(color="#ffffff", width=1)
        ),
        fillcolor="rgba(53,221,255,.12)"
    )

    style_chart(fig_month, 400)
    st.plotly_chart(fig_month, use_container_width=True)


# =========================================================
# MACHINE LEARNING
# =========================================================

st.markdown("---")
st.markdown("""
<div class="section-head">
    <div class="symbol">🤖</div>
    <h3 style="margin:0;">Analisis Machine Learning</h3>
</div>
<div class="section-sub">
    Distribusi hasil prediksi dan evaluasi performa model klasifikasi.
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1, 1], gap="large")

with left:
    dist = (
        filtered_pred["PredictionLabel"]
        .value_counts()
        .rename_axis("Kategori")
        .reset_index(name="Jumlah")
    )

    fig_dist = px.pie(
        dist,
        names="Kategori",
        values="Jumlah",
        hole=0.68,
        title="Distribusi Hasil Prediksi",
        color="Kategori",
        color_discrete_map={
            "Potensi Tinggi": "#35ddff",
            "Potensi Rendah": "#9561ff"
        }
    )

    fig_dist.update_traces(
        textposition="inside",
        textinfo="percent",
        marker=dict(
            line=dict(color="#0b1224", width=4)
        ),
        hole=0.68
    )

    # Satu update_layout saja agar tidak terjadi konflik legend
    fig_dist.update_layout(
        height=380,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#eaf0ff"),
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(
            orientation="h",
            y=-0.08,
            x=0.5,
            xanchor="center"
        )
    )

    st.plotly_chart(fig_dist, use_container_width=True)

with right:
    auc = meta.get("auc_roc", meta.get("auc", 0))
    accuracy = meta.get("accuracy", 0)
    f1 = meta.get("f1", meta.get("f1_score", 0))

    # Mendukung metadata yang menyimpan angka dalam format 0-1
    if accuracy > 1:
        accuracy = accuracy / 100
    if f1 > 1:
        f1 = f1 / 100
    if auc > 1:
        auc = auc / 100

    st.markdown("""
    <div class="panel">
        <h3 style="margin:0;">🏆 Evaluasi Model</h3>
        <p style="font-size:11px;color:#91a5c9;">
            Performa algoritma Random Forest Classifier
            berdasarkan data pengujian.
        </p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c = st.columns(3)

    with a:
        st.markdown(kpi_card(
            "🎯", "AUC-ROC", f"{auc:.3f}",
            "Kemampuan klasifikasi"
        ), unsafe_allow_html=True)

    with b:
        st.markdown(kpi_card(
            "✅", "Accuracy", f"{accuracy:.1%}",
            "Akurasi model"
        ), unsafe_allow_html=True)

    with c:
        st.markdown(kpi_card(
            "⚖️", "F1-score", f"{f1:.1%}",
            "Keseimbangan model"
        ), unsafe_allow_html=True)

    st.markdown("""
    <div class="panel" style="margin-top:15px;">
        <div style="font-size:12px;color:#aab8d3;">
            Algoritma yang digunakan
        </div>
        <div style="font-size:15px;color:#35ddff;font-weight:700;">
            Random Forest Classifier
        </div>
        <div style="font-size:11px;color:#8293b3;margin-top:8px;">
            Apache Spark MLlib
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "Nilai evaluasi menunjukkan performa model pada data pengujian, "
        "bukan jaminan hasil transaksi mendatang."
    )


# =========================================================
# EKSPLORASI DATA DAN REKOMENDASI
# =========================================================

st.markdown("---")
st.markdown("""
<div class="section-head">
    <div class="symbol">🔎</div>
    <h3 style="margin:0;">Eksplorasi Prediksi dan Rekomendasi</h3>
</div>
<div class="section-sub">
    Cari, filter, dan analisis hasil prediksi transaksi berdasarkan data.
</div>
""", unsafe_allow_html=True)

search = st.text_input(
    "🔍 Cari Invoice ID, Customer ID, atau Negara",
    placeholder="Masukkan kata kunci pencarian..."
)

table = filtered_pred.copy()

if search:
    mask = (
        table.astype(str)
        .apply(lambda col: col.str.contains(
            search, case=False, na=False
        ))
    ).any(axis=1)
    table = table[mask]

sort_options = [
    col for col in [
        "InvoiceRevenue",
        "HighValueProbability",
        "Country"
    ] if col in table.columns
]

c1, c2 = st.columns([2, 1])

with c1:
    sort_col = st.selectbox(
        "Urutkan berdasarkan",
        sort_options
    )

with c2:
    sort_order = st.selectbox(
        "Urutan data",
        ["Terbesar ke terkecil", "Terkecil ke terbesar"]
    )

ascending = sort_order == "Terkecil ke terbesar"

if sort_col:
    table = table.sort_values(
        sort_col,
        ascending=ascending
    )

st.caption(f"Jumlah data ditemukan: {len(table):,} transaksi")

st.dataframe(
    table,
    use_container_width=True,
    hide_index=True,
    height=420
)

csv = table.to_csv(index=False).encode("utf-8")

st.download_button(
    "⬇️ Download Hasil Eksplorasi CSV",
    data=csv,
    file_name="hasil_eksplorasi_retail.csv",
    mime="text/csv"
)


# =========================================================
# SIMULASI PREDIKSI
# =========================================================

st.markdown("---")
st.markdown("""
<div class="section-head">
    <div class="symbol">🧪</div>
    <h3 style="margin:0;">Simulasi Prediksi Transaksi</h3>
</div>
<div class="section-sub">
    Cari transaksi historis yang paling mendekati parameter simulasi.
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="panel">', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    qty = st.number_input(
        "📦 Jumlah barang",
        min_value=1,
        max_value=100000,
        value=20
    )

with col2:
    products = st.number_input(
        "🛍️ Jumlah produk unik",
        min_value=1,
        max_value=10000,
        value=5
    )

with col3:
    avg_price = st.number_input(
        "💷 Rata-rata harga (£)",
        min_value=0.01,
        value=10.0
    )

if st.button("🚀 Cari Transaksi Pembanding"):
    candidates = filtered_pred.copy()

    required = [
        "TotalQuantity",
        "UniqueProducts",
        "AverageUnitPrice",
        "HighValueProbability"
    ]

    if candidates.empty or not all(
        col in candidates.columns for col in required
    ):
        st.warning("Data pembanding tidak tersedia.")
    else:
        candidates = candidates.dropna(subset=required).copy()

        candidates["distance"] = (
            (candidates["TotalQuantity"] - qty).abs()
            / max(qty, 1)
            +
            (candidates["UniqueProducts"] - products).abs()
            / max(products, 1)
            +
            (candidates["AverageUnitPrice"] - avg_price).abs()
            / max(avg_price, 0.01)
        )

        if candidates.empty:
            st.info("Tidak ada transaksi yang dapat dibandingkan.")
        else:
            nearest = candidates.nsmallest(
                1, "distance"
            ).iloc[0]

            st.success(
                f"Transaksi pembanding: {nearest['InvoiceNo']}"
            )

            result1, result2 = st.columns(2)

            with result1:
                st.metric(
                    "Kategori Prediksi",
                    nearest["PredictionLabel"]
                )

            with result2:
                st.metric(
                    "Probabilitas Potensi Tinggi",
                    f"{nearest['HighValueProbability']:.1%}"
                )

            st.info(
                f"Rekomendasi: {nearest.get('Recommendation', '-')}"
            )

st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# FOOTER
# =========================================================

st.markdown("""
<div class="footer">
    <div style="font-size:19px;margin-bottom:8px;">✦</div>
    <strong>RETAIL CUSTOMER & TRANSACTION ANALYTICS</strong><br>
    Powered by Apache Spark • Python • Streamlit • Plotly<br>
    <br>
    Dataset:
    <a href="https://archive.ics.uci.edu/dataset/352/online+retail"
       target="_blank" style="color:#35ddff;">
       UCI Machine Learning Repository – Online Retail
    </a>
    <br><br>
    <span style="color:#536887;">
        BIG DATA & ANALYTICS PROJECT
    </span>
</div>
""", unsafe_allow_html=True)
