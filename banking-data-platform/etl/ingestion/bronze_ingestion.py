"""
================================================================
BRONZE INGESTION
================================================================
Loads raw CSV files into the Bronze layer with NO transformations.

Logs every ingestion run to bronze_ingestion_audit for governance.
================================================================
"""

import csv
import sys
from datetime import datetime
from pathlib import Path

# Make sibling modules importable
sys.path.insert(0, str(Path(__file__).parent.parent))
from setup_database import get_connection

RAW_DIR = Path(__file__).parent.parent.parent / "data" / "raw"


def log_audit(source_system, table_name, file_name, ingested, rejected, start, end, status, err=None):
    """Write a row to the ingestion audit log."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO bronze_ingestion_audit
        (source_system, table_name, source_file_name, records_ingested, records_rejected,
         ingestion_start, ingestion_end, status, error_message, executed_by)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, (source_system, table_name, file_name, ingested, rejected,
          start, end, status, err, "etl_pipeline"))
    conn.commit()
    conn.close()


def ingest_csv_to_bronze(csv_file: Path, table_name: str, source_system: str):
    """Generic CSV-to-Bronze loader."""
    print(f"\n[BRONZE] Ingesting {csv_file.name} -> {table_name}")
    start = datetime.now()
    ingested = 0
    rejected = 0

    conn = get_connection()
    cur = conn.cursor()
    # Truncate target (full reload pattern for demo; in prod use incremental MERGE)
    cur.execute(f"DELETE FROM {table_name}")

    try:
        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames + ["source_file_name"]
            placeholders = ",".join(["?"] * len(cols))
            col_list = ",".join(cols)
            insert_sql = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"

            batch = []
            for row in reader:
                row["source_file_name"] = csv_file.name
                batch.append(tuple(row[c] for c in cols))
                if len(batch) >= 1000:
                    cur.executemany(insert_sql, batch)
                    ingested += len(batch)
                    batch = []
            if batch:
                cur.executemany(insert_sql, batch)
                ingested += len(batch)

        conn.commit()
        status = "SUCCESS"
        err = None
    except Exception as e:
        status = "FAILED"
        err = str(e)
        print(f"  ERROR: {e}")
    finally:
        conn.close()

    end = datetime.now()
    log_audit(source_system, table_name, csv_file.name, ingested, rejected, start, end, status, err)
    print(f"  -> {ingested:,} records ingested in {(end - start).total_seconds():.2f}s")
    return ingested


def run_bronze_ingestion():
    """Orchestrate ingestion of all source files."""
    print("=" * 60)
    print("BRONZE LAYER INGESTION")
    print("=" * 60)

    jobs = [
        ("customers.csv",    "bronze_raw_customers",    "CORE_BANKING"),
        ("accounts.csv",     "bronze_raw_accounts",     "CORE_BANKING"),
        ("transactions.csv", "bronze_raw_transactions", "TXN_FEED"),
        ("branches.csv",     "bronze_raw_branches",     "BRANCH_MGMT"),
    ]

    total = 0
    for filename, table, src in jobs:
        path = RAW_DIR / filename
        if not path.exists():
            print(f"  SKIP: {path} not found. Run generate_sample_data.py first.")
            continue
        total += ingest_csv_to_bronze(path, table, src)

    print(f"\n✓ Bronze ingestion complete. Total records: {total:,}")


if __name__ == "__main__":
    run_bronze_ingestion()
