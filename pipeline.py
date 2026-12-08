
"""
End-to-end Big Data Analytics Pipeline
Dataset : UCI Online Retail
Process : Cleaning -> Aggregation -> Classification
          -> Evaluation -> Recommendation
Run     : python pipeline.py
"""

from pathlib import Path
import urllib.request
import zipfile
import json

import pandas as pd

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import DoubleType

from pyspark.ml import Pipeline
from pyspark.ml.feature import (
    StringIndexer,
    OneHotEncoder,
    VectorAssembler
)
from pyspark.ml.classification import RandomForestClassifier
from pyspark.ml.evaluation import (
    BinaryClassificationEvaluator,
    MulticlassClassificationEvaluator
)


# ============================================================
# 1. KONFIGURASI DIREKTORI
# ============================================================

ROOT = Path(__file__).resolve().parent

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
ART = ROOT / "artifacts"

RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"

ZIP_PATH = RAW / "online_retail.zip"
XLSX_PATH = RAW / "Online Retail.xlsx"


# ============================================================
# 2. DOWNLOAD DATASET
# ============================================================

def download_dataset():

    if not XLSX_PATH.exists():

        print("Downloading UCI Online Retail dataset...", flush=True)

        urllib.request.urlretrieve(URL, ZIP_PATH)

        with zipfile.ZipFile(ZIP_PATH) as zf:

            candidates = [
                name for name in zf.namelist()
                if name.lower().endswith(".xlsx")
            ]

            if not candidates:
                raise RuntimeError(
                    "File Excel tidak ditemukan di arsip UCI."
                )

            with zf.open(candidates[0]) as src:
                with open(XLSX_PATH, "wb") as dst:
                    dst.write(src.read())

    print("Dataset siap digunakan.", flush=True)

    return XLSX_PATH


# ============================================================
# 3. MAIN PIPELINE
# ============================================================

def main():

    spark = None

    try:

        # ----------------------------------------------------
        # A. MEMBACA DATASET
        # ----------------------------------------------------

        download_dataset()

        print("\n[1] Reading source data...", flush=True)

        pdf = pd.read_excel(
            XLSX_PATH,
            engine="openpyxl"
        )

        pdf.columns = [
            str(column).strip().replace(" ", "_")
            for column in pdf.columns
        ]

        print(
            f"Jumlah data mentah: {len(pdf):,} baris",
            flush=True
        )

        # ----------------------------------------------------
        # B. MEMBUAT SPARK SESSION
        # ----------------------------------------------------

        print("\n[2] Starting Spark Session...", flush=True)

        spark = (
            SparkSession.builder
            .appName("OnlineRetailBigDataAnalytics")
            .master("local[*]")
            .config("spark.sql.shuffle.partitions", "8")
            .getOrCreate()
        )

        spark.sparkContext.setLogLevel("ERROR")

        sdf = spark.createDataFrame(pdf)

        # Normalisasi tipe data
        sdf = (
            sdf
            .withColumn(
                "InvoiceDate",
                F.to_timestamp("InvoiceDate")
            )
            .withColumn(
                "Quantity",
                F.col("Quantity").cast("double")
            )
            .withColumn(
                "UnitPrice",
                F.col("UnitPrice").cast("double")
            )
            .withColumn(
                "CustomerID",
                F.col("CustomerID").cast("string")
            )
            .withColumn(
                "InvoiceNo",
                F.col("InvoiceNo").cast("string")
            )
            .withColumn(
                "Country",
                F.trim(F.col("Country"))
            )
        )

        print("Spark Session berhasil dibuat.", flush=True)

        # ----------------------------------------------------
        # C. DATA CLEANING
        # ----------------------------------------------------

        print("\n[3] Cleaning data...", flush=True)

        clean = (
            sdf.filter(
                F.col("InvoiceNo").isNotNull()
                & F.col("InvoiceDate").isNotNull()
                & F.col("CustomerID").isNotNull()
                & F.col("Country").isNotNull()
                & (F.col("Quantity") > 0)
                & (F.col("UnitPrice") > 0)
                & (~F.col("InvoiceNo").startswith("C"))
            )
            .withColumn(
                "LineRevenue",
                F.col("Quantity") * F.col("UnitPrice")
            )
        )

        rows_clean = clean.count()

        print(
            f"Data setelah cleaning: {rows_clean:,} baris",
            flush=True
        )

        # ----------------------------------------------------
        # D. AGREGASI DATA PER INVOICE
        # ----------------------------------------------------

        print("\n[4] Aggregating invoice data...", flush=True)

        invoice = (
            clean.groupBy("InvoiceNo")
            .agg(
                F.first("CustomerID").alias("CustomerID"),
                F.first("Country").alias("Country"),
                F.min("InvoiceDate").alias("InvoiceDate"),
                F.sum("Quantity").alias("TotalQuantity"),
                F.countDistinct("StockCode").alias("UniqueProducts"),
                F.avg("UnitPrice").alias("AverageUnitPrice"),
                F.sum("LineRevenue").alias("InvoiceRevenue")
            )
            .withColumn(
                "Hour",
                F.hour("InvoiceDate")
            )
            .withColumn(
                "DayOfWeek",
                F.dayofweek("InvoiceDate")
            )
            .withColumn(
                "Month",
                F.month("InvoiceDate")
            )
            .withColumn(
                "InvoiceDateStr",
                F.date_format("InvoiceDate", "yyyy-MM-dd")
            )
        )

        invoice_count = invoice.count()

        print(
            f"Jumlah invoice: {invoice_count:,}",
            flush=True
        )

        # ----------------------------------------------------
        # E. PEMBAGIAN DATA BERDASARKAN WAKTU
        # ----------------------------------------------------

        print("\n[5] Splitting data chronologically...", flush=True)

        cutoff_epoch = (
            invoice.select(
                F.percentile_approx(
                    F.unix_timestamp("InvoiceDate"),
                    0.8,
                    10000
                ).alias("cutoff")
            )
            .first()["cutoff"]
        )

        cutoff = (
            spark.sql(
                f"SELECT timestamp_seconds({int(cutoff_epoch)}) AS cutoff"
            )
            .first()["cutoff"]
        )

        train_base = invoice.filter(
            F.col("InvoiceDate") <= F.lit(cutoff)
        )

        test_base = invoice.filter(
            F.col("InvoiceDate") > F.lit(cutoff)
        )

        threshold = train_base.approxQuantile(
            "InvoiceRevenue",
            [0.70],
            0.01
        )[0]

        train = train_base.withColumn(
            "label",
            (
                F.col("InvoiceRevenue") >= F.lit(threshold)
            ).cast("double")
        )

        test = test_base.withColumn(
            "label",
            (
                F.col("InvoiceRevenue") >= F.lit(threshold)
            ).cast("double")
        )

        train_count = train.count()
        test_count = test.count()

        print(f"Data training: {train_count:,}", flush=True)
        print(f"Data testing : {test_count:,}", flush=True)

        # ----------------------------------------------------
        # F. FEATURE ENGINEERING
        # ----------------------------------------------------

        print("\n[6] Preparing machine learning features...", flush=True)

        country_idx = StringIndexer(
            inputCol="Country",
            outputCol="CountryIndex",
            handleInvalid="keep"
        )

        country_ohe = OneHotEncoder(
            inputCols=["CountryIndex"],
            outputCols=["CountryVec"]
        )

        assembler = VectorAssembler(
            inputCols=[
                "TotalQuantity",
                "UniqueProducts",
                "AverageUnitPrice",
                "Hour",
                "DayOfWeek",
                "Month",
                "CountryVec"
            ],
            outputCol="features",
            handleInvalid="keep"
        )

        # ----------------------------------------------------
        # G. RANDOM FOREST CLASSIFIER
        # ----------------------------------------------------

        rf = RandomForestClassifier(
            labelCol="label",
            featuresCol="features",
            predictionCol="prediction",
            probabilityCol="probability",
            numTrees=80,
            maxDepth=8,
            seed=42
        )

        pipeline = Pipeline(
            stages=[
                country_idx,
                country_ohe,
                assembler,
                rf
            ]
        )

        print(
            "\n[7] CHECKPOINT 1: Mulai training Random Forest...",
            flush=True
        )

        model = pipeline.fit(train)

        print(
            "[7] CHECKPOINT 2: Training selesai.",
            flush=True
        )

        # ----------------------------------------------------
        # H. PREDIKSI
        # ----------------------------------------------------

        print("\n[8] Menjalankan prediksi...", flush=True)

        pred = model.transform(test)

        print("Prediksi selesai.", flush=True)

        # ----------------------------------------------------
        # I. EVALUASI MODEL
        # ----------------------------------------------------

        print("\n[9] Menghitung AUC...", flush=True)

        auc = BinaryClassificationEvaluator(
            labelCol="label",
            rawPredictionCol="rawPrediction",
            metricName="areaUnderROC"
        ).evaluate(pred)

        print(f"AUC-ROC: {auc:.4f}", flush=True)

        print("\nMenghitung Accuracy...", flush=True)

        acc = MulticlassClassificationEvaluator(
            labelCol="label",
            predictionCol="prediction",
            metricName="accuracy"
        ).evaluate(pred)

        print(f"Accuracy: {acc:.4f}", flush=True)

        print("\nMenghitung F1 Score...", flush=True)

        f1 = MulticlassClassificationEvaluator(
            labelCol="label",
            predictionCol="prediction",
            metricName="f1"
        ).evaluate(pred)

        print(f"F1 Score: {f1:.4f}", flush=True)

        # ----------------------------------------------------
        # J. MENYIMPAN MODEL
        # ----------------------------------------------------

        print("\n[10] Saving Random Forest model...", flush=True)

        model_path = ART / "random_forest_pipeline"

        model.write().overwrite().save(str(model_path))

        print("Model berhasil disimpan.", flush=True)

        # ----------------------------------------------------
        # K. MEMBUAT REKOMENDASI BISNIS
        # ----------------------------------------------------

        print("\n[11] Creating business recommendations...", flush=True)

        prob_udf = F.udf(
            lambda v: float(v[1]),
            DoubleType()
        )

        result = (
            pred
            .withColumn(
                "HighValueProbability",
                prob_udf("probability")
            )
            .withColumn(
                "PredictionLabel",
                F.when(
                    F.col("prediction") == 1.0,
                    "Potensi Tinggi"
                ).otherwise("Potensi Rendah")
            )
            .withColumn(
                "Recommendation",
                F.when(
                    F.col("prediction") == 1.0,
                    "Prioritaskan program loyalitas dan penawaran produk premium"
                ).otherwise(
                    "Berikan promo bundling atau diskon untuk mendorong nilai transaksi"
                )
            )
            .select(
                "InvoiceNo",
                "CustomerID",
                "Country",
                "InvoiceDateStr",
                "TotalQuantity",
                "UniqueProducts",
                "AverageUnitPrice",
                "InvoiceRevenue",
                "HighValueProbability",
                "PredictionLabel",
                "Recommendation"
            )
        )

        # ----------------------------------------------------
        # L. MENYIMPAN HASIL PREDIKSI
        # ----------------------------------------------------

        print("\n[12] Saving prediction results...", flush=True)

        result.coalesce(1).write.mode(
            "overwrite"
        ).option(
            "header", True
        ).csv(str(OUT / "predictions_csv"))

        print("Hasil prediksi berhasil disimpan.", flush=True)

        # ----------------------------------------------------
        # M. MENYIMPAN DATA INVOICE
        # ----------------------------------------------------

        print("\n[13] Saving invoice data...", flush=True)

        invoice.select(
            "InvoiceNo",
            "Country",
            "InvoiceDateStr",
            "TotalQuantity",
            "UniqueProducts",
            "AverageUnitPrice",
            "InvoiceRevenue",
            "Month"
        ).coalesce(1).write.mode(
            "overwrite"
        ).option(
            "header", True
        ).csv(str(OUT / "invoices_csv"))

        print("Data invoice berhasil disimpan.", flush=True)

        # ----------------------------------------------------
        # N. MENYIMPAN METADATA
        # ----------------------------------------------------

        print("\n[14] Saving metadata...", flush=True)

        metadata = {
            "dataset_source": "https://archive.ics.uci.edu/dataset/352/online+retail",
            "rows_raw": int(len(pdf)),
            "rows_clean": int(rows_clean),
            "invoices": int(invoice_count),
            "train_invoices": int(train_count),
            "test_invoices": int(test_count),
            "high_value_threshold": float(threshold),
            "auc_roc": float(auc),
            "accuracy": float(acc),
            "f1": float(f1),
            "time_cutoff": str(cutoff),
            "model": "Random Forest Classifier (Spark MLlib)"
        }

        metadata_path = ART / "metadata.json"

        metadata_path.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8"
        )

        # ----------------------------------------------------
        # O. SELESAI
        # ----------------------------------------------------

        print("\n" + "=" * 55, flush=True)
        print("PIPELINE BERHASIL DIJALANKAN!", flush=True)
        print("=" * 55, flush=True)

        print(
            json.dumps(metadata, indent=2),
            flush=True
        )

        print(
            f"\nMetadata tersimpan di: {metadata_path}",
            flush=True
        )

    finally:

        if spark is not None:
            spark.stop()
            print("\nSpark Session ditutup.", flush=True)


# ============================================================
# 4. PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
