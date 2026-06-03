"""
================================================================
PYSPARK SILVER TRANSFORMATION
================================================================
"""
import importlib

try:
    pyspark_sql = importlib.import_module("pyspark.sql")
    SparkSession = pyspark_sql.SparkSession
    F = importlib.import_module("pyspark.sql.functions")
    pyspark_types = importlib.import_module("pyspark.sql.types")
    StructType = pyspark_types.StructType
    StructField = pyspark_types.StructField
    StringType = pyspark_types.StringType
    DoubleType = pyspark_types.DoubleType
    TimestampType = pyspark_types.TimestampType
    IntegerType = pyspark_types.IntegerType
    pyspark_window = importlib.import_module("pyspark.sql.window")
    Window = pyspark_window.Window
except ImportError as exc:
    raise ImportError(
        "PySpark is required to run this script. Install with 'pip install pyspark==3.5.0' "
        "or execute this on a Databricks cluster."
    ) from exc


def get_spark():
    return (SparkSession.builder
            .appName("BankingSilverTransform")
            .config("spark.sql.shuffle.partitions", "8")
            .getOrCreate())


def transform_customers(spark, bronze_path: str, silver_path: str):
    """Read raw customers from Bronze (Delta), cleanse, write to Silver."""
    print("Reading bronze customers...")
    df = spark.read.format("delta").load(f"{bronze_path}/raw_customers")

    cleaned = (df
        # Parse multiple date formats — coalesce returns the first non-null
        .withColumn("dob_parsed", F.coalesce(
            F.to_date("date_of_birth", "yyyy-MM-dd"),
            F.to_date("date_of_birth", "dd/MM/yyyy"),
            F.to_date("date_of_birth", "MM/dd/yyyy"),
        ))
        .withColumn("age", F.floor(F.months_between(F.current_date(), F.col("dob_parsed")) / 12))
        .withColumn("full_name", F.concat_ws(" ", "first_name", "last_name"))
        # Validate KYC status
        .withColumn("kyc_status",
            F.when(F.col("kyc_status").isin("VERIFIED","PENDING","REJECTED","EXPIRED"),
                   F.col("kyc_status"))
             .otherwise(F.lit("PENDING")))
        # Validate segment
        .withColumn("customer_segment",
            F.when(F.col("customer_segment").isin("RETAIL","PREMIUM","BUSINESS","PRIVATE"),
                   F.col("customer_segment"))
             .otherwise(F.lit("RETAIL")))
        # DQ score
        .withColumn("data_quality_score",
            F.lit(100.0)
             - F.when(F.col("email").isNull() | ~F.col("email").contains("@"), 15).otherwise(0)
             - F.when(F.col("phone").isNull(), 10).otherwise(0)
             - F.when(F.col("dob_parsed").isNull(), 20).otherwise(0)
             - F.when(F.col("postal_code").isNull(), 10).otherwise(0))
        .withColumn("record_created_at", F.current_timestamp())
        .withColumn("is_active", F.lit(True))
    )

    final = cleaned.select(
        "customer_id","first_name","last_name","full_name",
        F.col("dob_parsed").alias("date_of_birth"),
        "age","email","phone","address_line","city","province","postal_code",
        F.coalesce("country", F.lit("CA")).alias("country"),
        "kyc_status","customer_segment",
        F.to_date("onboarding_date","yyyy-MM-dd").alias("onboarding_date"),
        "is_active","record_created_at","source_system","data_quality_score",
    )

    print(f"Writing {final.count():,} customer rows to silver...")
    (final.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(f"{silver_path}/customers"))


def transform_transactions(spark, bronze_path: str, silver_path: str):
    """Deduplicate, validate, and flag suspicious transactions."""
    print("Reading bronze transactions...")
    df = spark.read.format("delta").load(f"{bronze_path}/raw_transactions")

    # Deduplicate on transaction_id (keep first by ingestion_timestamp)
    dedup_window = Window.partitionBy("transaction_id").orderBy("ingestion_timestamp")
    dedup = (df.withColumn("rn", F.row_number().over(dedup_window))
               .filter("rn = 1")
               .drop("rn"))

    cleaned = (dedup
        .withColumn("amount", F.col("amount").cast(DoubleType()))
        .withColumn("balance_after", F.col("balance_after").cast(DoubleType()))
        .withColumn("transaction_date", F.to_timestamp("transaction_date"))
        # Reject invalid amounts
        .filter("amount IS NOT NULL AND amount > 0")
        # AML rules
        .withColumn("is_suspicious",
            ((F.col("amount") >= 10000) |
             ((F.col("channel") == "ATM") & (F.col("amount") >= 3000))))
        .withColumn("record_created_at", F.current_timestamp())
    )

    print(f"Writing {cleaned.count():,} transaction rows to silver...")
    (cleaned.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .partitionBy("transaction_date")     # partition for query performance
        .save(f"{silver_path}/transactions"))


if __name__ == "__main__":
    spark = get_spark()
    bronze_path = "abfss://[email protected]/banking"
    silver_path = "abfss://[email protected]/banking"

    transform_customers(spark, bronze_path, silver_path)
    transform_transactions(spark, bronze_path, silver_path)

    print("✓ PySpark Silver transformation complete.")
    spark.stop()
