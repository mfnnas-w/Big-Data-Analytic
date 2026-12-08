from pathlib import Path
import json
import glob
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parent
PRED_DIR = ROOT / "data" / "processed" / "predictions_csv"
INV_DIR = ROOT / "data" / "processed" / "invoices_csv"
META = ROOT / "artifacts" / "metadata.json"

st.set_page_config(page_title="Retail Big Data Analytics", page_icon="📊", layout="wide")

def read_spark_csv(folder):
    files = glob.glob(str(folder / "part-*.csv"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

@st.cache_data
def load_data():
    pred = read_spark_csv(PRED_DIR)
    inv = read_spark_csv(INV_DIR)
    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    for df in (pred, inv):
        if not df.empty:
            for col in ["InvoiceRevenue", "TotalQuantity", "UniqueProducts", "AverageUnitPrice",
                        "HighValueProbability", "Month"]:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
    return pred, inv, meta

st.title("📊 Retail Customer & Transaction Analytics")
st.caption("Dashboard analitik transaksi ritel, prediksi nilai transaksi, dan rekomendasi bisnis berbasis PySpark.")

pred, inv, meta = load_data()
if pred.empty or inv.empty:
    st.warning("Data hasil pipeline belum ditemukan. Jalankan `python pipeline.py` terlebih dahulu, lalu refresh dashboard.")
    st.code("python pipeline.py\nstreamlit run app.py", language="bash")
    st.stop()

# Dynamic filters
st.sidebar.header("Filter Dashboard")
countries = sorted(inv["Country"].dropna().unique().tolist())
selected_countries = st.sidebar.multiselect("Negara", countries, default=countries)
months = sorted(inv["Month"].dropna().astype(int).unique().tolist())
selected_months = st.sidebar.multiselect("Bulan", months, default=months, format_func=lambda x: f"Bulan {x}")
pred_options = ["Semua", "Potensi Tinggi", "Potensi Rendah"]
selected_prediction = st.sidebar.selectbox("Kategori prediksi", pred_options)

filtered_inv = inv[inv["Country"].isin(selected_countries) & inv["Month"].isin(selected_months)]
filtered_pred = pred[pred["Country"].isin(selected_countries)]
if selected_prediction != "Semua":
    filtered_pred = filtered_pred[filtered_pred["PredictionLabel"] == selected_prediction]

# KPIs
total_revenue = filtered_inv["InvoiceRevenue"].sum()
total_invoices = len(filtered_inv)
avg_revenue = filtered_inv["InvoiceRevenue"].mean() if total_invoices else 0
high_share = (filtered_pred["PredictionLabel"].eq("Potensi Tinggi").mean() * 100) if len(filtered_pred) else 0
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Penjualan", f"£{total_revenue:,.2f}")
k2.metric("Jumlah Invoice", f"{total_invoices:,}")
k3.metric("Rata-rata Nilai Invoice", f"£{avg_revenue:,.2f}")
k4.metric("Prediksi Potensi Tinggi", f"{high_share:.1f}%")

st.divider()
left, right = st.columns(2)
with left:
    by_country = (filtered_inv.groupby("Country", as_index=False)["InvoiceRevenue"].sum()
                  .sort_values("InvoiceRevenue", ascending=False).head(12))
    fig_country = px.bar(by_country, x="Country", y="InvoiceRevenue",
                         title="12 Negara dengan Penjualan Tertinggi",
                         labels={"InvoiceRevenue": "Penjualan (£)", "Country": "Negara"},
                         hover_data={"InvoiceRevenue": ":,.2f"})
    st.plotly_chart(fig_country, use_container_width=True)
with right:
    by_month = filtered_inv.groupby("Month", as_index=False)["InvoiceRevenue"].sum().sort_values("Month")
    fig_month = px.line(by_month, x="Month", y="InvoiceRevenue", markers=True,
                        title="Tren Penjualan Bulanan",
                        labels={"Month": "Bulan", "InvoiceRevenue": "Penjualan (£)"},
                        hover_data={"InvoiceRevenue": ":,.2f"})
    st.plotly_chart(fig_month, use_container_width=True)

left, right = st.columns(2)
with left:
    dist = filtered_pred["PredictionLabel"].value_counts().rename_axis("Kategori").reset_index(name="Jumlah")
    fig_dist = px.pie(dist, names="Kategori", values="Jumlah", hole=0.45,
                      title="Distribusi Hasil Prediksi")
    st.plotly_chart(fig_dist, use_container_width=True)
with right:
    if "auc_roc" in meta:
        st.subheader("Evaluasi Model")
        a, b, c = st.columns(3)
        a.metric("AUC-ROC", f"{meta['auc_roc']:.3f}")
        b.metric("Accuracy", f"{meta['accuracy']:.3f}")
        c.metric("F1-score", f"{meta['f1']:.3f}")
        st.caption(f"Model: {meta.get('model', 'Random Forest')} | Cutoff waktu: {meta.get('time_cutoff', '-')}")

st.subheader("Eksplorasi Prediksi dan Rekomendasi")
search = st.text_input("Cari Invoice ID, Customer ID, atau negara")
table = filtered_pred.copy()
if search:
    mask = (table.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False))).any(axis=1)
    table = table[mask]
sort_col = st.selectbox("Urutkan tabel berdasarkan", ["InvoiceRevenue", "HighValueProbability", "Country"])
ascending = st.checkbox("Urutan naik", value=False)
table = table.sort_values(sort_col, ascending=ascending)
st.dataframe(table, use_container_width=True, hide_index=True)

st.subheader("Simulasi Prediksi Sederhana")
st.caption("Simulasi menggunakan probabilitas hasil prediksi transaksi uji yang paling mendekati parameter input. Ini merupakan pendekatan demonstrasi; prediksi model baru dapat dilakukan melalui pipeline Spark.")
col1, col2, col3 = st.columns(3)
with col1:
    qty = st.number_input("Jumlah barang", min_value=1, max_value=5000, value=20)
with col2:
    products = st.number_input("Jumlah produk unik", min_value=1, max_value=500, value=5)
with col3:
    avg_price = st.number_input("Rata-rata harga (£)", min_value=0.01, value=10.0)
if st.button("Cari transaksi pembanding"):
    candidates = filtered_pred.copy()
    candidates["distance"] = (
        (candidates["TotalQuantity"] - qty).abs() / max(qty, 1) +
        (candidates["UniqueProducts"] - products).abs() / max(products, 1) +
        (candidates["AverageUnitPrice"] - avg_price).abs() / max(avg_price, 0.01)
    )
    if candidates.empty:
        st.info("Tidak ada data untuk filter yang dipilih.")
    else:
        nearest = candidates.nsmallest(1, "distance").iloc[0]
        st.success(f"Transaksi pembanding: {nearest['InvoiceNo']} — {nearest['PredictionLabel']}")
        st.write(f"Probabilitas potensi tinggi: **{nearest['HighValueProbability']:.1%}**")
        st.write(f"Rekomendasi: **{nearest['Recommendation']}**")

st.divider()
st.caption("Sumber dataset: UCI Machine Learning Repository – Online Retail Dataset | https://archive.ics.uci.edu/dataset/352/online+retail")
