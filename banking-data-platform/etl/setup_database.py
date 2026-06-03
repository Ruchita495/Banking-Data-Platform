"""
================================================================
DATABASE SETUP
================================================================
Initializes the SQLite database with all schemas (Bronze/Silver/Gold).
SQLite is used here for portability.
================================================================
"""

import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = PROJECT_ROOT / "data" / "banking_dwh.db"
SQL_DIR = PROJECT_ROOT / "sql" / "schemas"
VIEW_DIR = PROJECT_ROOT / "sql" / "views"


def get_connection():
    """Return a SQLite connection with foreign keys enabled."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database():
    """Create database file and run all schema DDL scripts."""
    print(f"Initializing database at: {DB_PATH}")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # SQLite doesn't support full schema syntax — we'll prefix tables instead
    # Replace 'CREATE SCHEMA' lines and 'schema.table' with 'schema_table'
    conn = get_connection()
    cur = conn.cursor()

    schema_files = sorted(SQL_DIR.glob("*.sql"))
    for sf in schema_files:
        print(f"  Running {sf.name}...")
        sql = sf.read_text()
        # SQLite-compat: remove CREATE SCHEMA, treat 'schema.table' as 'schema_table'
        sql = sql.replace("CREATE SCHEMA IF NOT EXISTS bronze;", "")
        sql = sql.replace("CREATE SCHEMA IF NOT EXISTS silver;", "")
        sql = sql.replace("CREATE SCHEMA IF NOT EXISTS gold;",   "")
        sql = sql.replace("bronze.", "bronze_")
        sql = sql.replace("silver.", "silver_")
        sql = sql.replace("gold.",   "gold_")
        # SQLite uses different generated-column syntax — drop the GENERATED clause
        # for the simple demo; full_name will be computed in queries instead.
        sql = sql.replace(
            "full_name             VARCHAR(200) GENERATED ALWAYS AS (first_name || ' ' || last_name),",
            "full_name             VARCHAR(200),"
        )
        try:
            cur.executescript(sql)
        except sqlite3.Error as e:
            print(f"    ERROR in {sf.name}: {e}")
            raise

    # Run views (after tables exist)
    for vf in sorted(VIEW_DIR.glob("*.sql")):
        print(f"  Running view {vf.name}...")
        sql = vf.read_text()
        sql = sql.replace("bronze.", "bronze_").replace("silver.", "silver_").replace("gold.", "gold_")
        try:
            cur.executescript(sql)
        except sqlite3.Error as e:
            print(f"    WARN: {e}")    # views may fail until data exists; that's OK

    conn.commit()
    conn.close()
    print("✓ Database initialized successfully.")


def seed_dq_rules():
    """Load some example data quality rules into the rules engine."""
    print("Seeding DQ rules...")
    rules = [
        ("customer_id_not_null",       "silver_customers",    "customer_id",   "NOT_NULL", "customer_id IS NOT NULL", "ERROR"),
        ("email_format_check",         "silver_customers",    "email",         "REGEX",    r"email LIKE '%@%.%'",     "WARNING"),
        ("kyc_status_valid",           "silver_customers",    "kyc_status",    "RANGE",    "kyc_status IN ('VERIFIED','PENDING','REJECTED','EXPIRED')", "ERROR"),
        ("account_balance_not_null",   "silver_accounts",     "balance",       "NOT_NULL", "balance IS NOT NULL",     "ERROR"),
        ("txn_amount_positive",        "silver_transactions", "amount",        "RANGE",    "amount > 0",              "ERROR"),
        ("txn_id_unique",              "silver_transactions", "transaction_id","UNIQUE",   "COUNT(DISTINCT transaction_id) = COUNT(*)", "ERROR"),
        ("txn_date_recent",            "silver_transactions", "transaction_date","RANGE",  "transaction_date >= '2020-01-01'", "WARNING"),
    ]
    conn = get_connection()
    cur = conn.cursor()
    for r in rules:
        cur.execute("""
            INSERT INTO silver_dq_rules (rule_name, table_name, column_name, rule_type, rule_expression, severity)
            VALUES (?,?,?,?,?,?)
        """, r)
    conn.commit()
    conn.close()
    print(f"  -> Seeded {len(rules)} DQ rules")


def seed_lineage():
    """Document data lineage — where each Silver column comes from."""
    print("Seeding data lineage...")
    lineage = [
        ("silver_customers", "customer_id",     "bronze_raw_customers", "customer_id",     "Direct copy",                 "customer_ingestion"),
        ("silver_customers", "date_of_birth",   "bronze_raw_customers", "date_of_birth",   "Parse multiple date formats", "customer_ingestion"),
        ("silver_customers", "age",             "bronze_raw_customers", "date_of_birth",   "Derived: years since DOB",    "customer_ingestion"),
        ("silver_accounts",  "balance",         "bronze_raw_accounts",  "balance",         "Cast to DECIMAL(18,2)",       "account_ingestion"),
        ("silver_transactions", "amount",       "bronze_raw_transactions", "amount",       "Cast to DECIMAL, reject if <=0", "transaction_ingestion"),
        ("gold_fact_transactions", "amount_cad","silver_transactions",     "amount",       "FX conversion to CAD",        "gold_build"),
        ("gold_dim_customer", "age_band",       "silver_customers",        "age",          "CASE WHEN age BETWEEN ranges","gold_build"),
    ]
    conn = get_connection()
    cur = conn.cursor()
    for l in lineage:
        cur.execute("""
            INSERT INTO silver_data_lineage (target_table, target_column, source_table, source_column, transformation_logic, pipeline_name)
            VALUES (?,?,?,?,?,?)
        """, l)
    conn.commit()
    conn.close()
    print(f"  -> Seeded {len(lineage)} lineage entries")


if __name__ == "__main__":
    init_database()
    seed_dq_rules()
    seed_lineage()
    print("\n✓ Database ready.")
