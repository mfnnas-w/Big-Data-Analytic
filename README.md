# Retail Customer & Transaction Analytics

Proyek Big Data & Analitik menggunakan PySpark, Spark MLlib, Streamlit, dan Plotly.

## 1. Tujuan
Menganalisis transaksi ritel, mengeksplorasi tren penjualan, memprediksi transaksi bernilai tinggi/rendah, dan menghasilkan rekomendasi tindakan bisnis.

## 2. Dataset
UCI Online Retail Dataset  
https://archive.ics.uci.edu/dataset/352/online+retail

Dataset berisi transaksi ritel periode Desember 2010–Desember 2011. Pipeline mengunduh file sumber secara otomatis ke `data/raw/`.

## 3. Persyaratan
- Python 3.10 atau 3.11
- Java 8/11/17 (dibutuhkan PySpark; Java 17 direkomendasikan)
- RAM disarankan minimal 8 GB
- Koneksi internet saat pertama kali mengunduh dataset

## 4. Instalasi di Windows (PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
Jika PowerShell memblokir aktivasi:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Pastikan Java tersedia:
```powershell
java -version
```

## 5. Menjalankan pipeline
Jalankan satu kali untuk mengunduh data, membersihkan data, membentuk fitur invoice, melatih model, mengevaluasi model, dan menyimpan hasil:
```powershell
python pipeline.py
```

Hasil:
- `data/processed/invoices_csv/` – data invoice hasil agregasi
- `data/processed/predictions_csv/` – prediksi dan rekomendasi
- `artifacts/random_forest_pipeline/` – model Spark MLlib
- `artifacts/metadata.json` – metrik evaluasi dan informasi pipeline

Folder hasil Spark berisi file `part-*.csv`; jangan hanya mengambil folder `_SUCCESS`.

## 6. Menjalankan dashboard
Setelah pipeline selesai:
```powershell
streamlit run app.py
```
Buka alamat localhost yang ditampilkan Streamlit (biasanya http://localhost:8501).

## 7. Alur analitik
1. Cleaning: menghapus invoice/customer/country kosong, transaksi pembatalan, kuantitas dan harga tidak valid.
2. Feature engineering: agregasi per invoice, total kuantitas, produk unik, rata-rata harga, jam, hari, bulan.
3. EDA: KPI, penjualan per negara, tren bulanan, distribusi prediksi.
4. Predictive: Random Forest Classifier menggunakan Spark MLlib. Target high-value ditentukan dari persentil ke-70 revenue pada data latih. Split data dilakukan secara kronologis.
5. Prescriptive: prediksi potensi tinggi diarahkan ke program loyalitas/penawaran premium; potensi rendah diarahkan ke promo bundling/diskon.
6. Dashboard: filter negara, bulan, dan kategori prediksi; grafik interaktif; pencarian, sorting tabel; simulasi pembanding.

## 8. Catatan metodologis
- InvoiceRevenue dipakai untuk membentuk label, bukan sebagai fitur model, untuk menghindari target leakage.
- Pembagian train/test berdasarkan waktu, bukan acak.
- Simulasi dashboard pada versi awal menggunakan transaksi pembanding terdekat dari hasil prediksi uji. Untuk demonstrasi inferensi model yang sesungguhnya, tahap lanjutan dapat memuat model tersimpan dan menerapkan preprocessing yang sama pada input baru.
- Ambang high-value adalah persentil 70 dari revenue pada data latih, bukan standar industri.
- Dataset ini berdenominasi pound sterling (£).

## 9. Pembagian peran anggota
- Data & ML Engineer: download, cleaning, feature engineering, training, evaluasi, dokumentasi pipeline.
- Dashboard Engineer: Streamlit, filter, grafik, tabel, simulasi, integrasi output.
- Business Analyst/Presenter: interpretasi KPI, aturan preskriptif, insight, slide, demo.
Jika anggota lebih banyak, pecah peran data engineering, ML/evaluasi, dashboard/UI, dan analyst/presenter.

## 10. Skenario demo 10–15 menit
1. (1 menit) masalah bisnis dan dataset.
2. (2 menit) alur PySpark dan proses cleaning/agregasi.
3. (2 menit) model, target, train/test, AUC/accuracy/F1.
4. (2 menit) aturan preskriptif dan contoh rekomendasi.
5. (4 menit) demo filter, KPI, grafik, pencarian/sorting tabel, simulasi.
6. (1–2 menit) kesimpulan dan kontribusi anggota.
