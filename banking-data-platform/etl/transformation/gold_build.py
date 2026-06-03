"""
================================================================
GOLD LAYER BUILD (Star Schema)
================================================================
Reads cleansed Silver data and builds the dimensional model:
  - Dimension tables (dim_customer, dim_date, dim_account, ...)
  - Fact tables (fact_transactions, fact_daily_balance)
  - Aggregated tables for fast dashboard queries

This is what the Angular dashboard reads from via the REST API.
================================================================
"""

import sys
from datetime import datetime, date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from setup_database import get_connection


# ---------- Helpers ----------

def age_band(age):
    if age is None:                return "UNKNOWN"
    if age < 26:                   return "18-25"
    if age < 36:                   return "26-35"
    if age < 46:                   return "36-45"
    if age < 56:                   return "46-55"
    if age < 66:                   return "56-65"
    return "65+"


def region_for_province(prov):
    return "EAST" if prov in ("ON","QC","NS","NB","NL","PE") else "WEST"


# ---------- Build dimensions ----------

def build_dim_date():
    print("\n[GOLD] Building dim_date...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_dim_date")

    start = date(2024, 1, 1)
    end   = date(2026, 12, 31)
    d = start
    rows = []
    while d <= end:
        date_sk = int(d.strftime("%Y%m%d"))
        rows.append((
            date_sk, d.isoformat(), d.strftime("%A"),
            d.day, d.timetuple().tm_yday, d.isocalendar()[1],
            d.month, d.strftime("%B"),
            (d.month - 1) // 3 + 1, d.year,
            1 if d.weekday() >= 5 else 0, 0,
            d.year, (d.month - 1) // 3 + 1
        ))
        d += timedelta(days=1)

    cur.executemany("""
        INSERT INTO gold_dim_date
        (date_sk, full_date, day_of_week, day_of_month, day_of_year, week_of_year,
         month_number, month_name, quarter, year, is_weekend, is_holiday,
         fiscal_year, fiscal_quarter)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, rows)
    conn.commit()
    conn.close()
    print(f"  -> {len(rows):,} date rows")


def build_dim_customer():
    print("\n[GOLD] Building dim_customer (SCD Type 2 — current only for demo)...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_dim_customer")

    today = date.today().isoformat()
    cur.execute("""
        INSERT INTO gold_dim_customer
        (customer_id, full_name, age_band, province, region, kyc_status,
         customer_segment, customer_tenure_years, effective_from, effective_to, is_current)
        SELECT
            customer_id,
            full_name,
            CASE
                WHEN age < 26 THEN '18-25'
                WHEN age < 36 THEN '26-35'
                WHEN age < 46 THEN '36-45'
                WHEN age < 56 THEN '46-55'
                WHEN age < 66 THEN '56-65'
                ELSE '65+' END,
            province,
            CASE WHEN province IN ('ON','QC','NS','NB','NL','PE') THEN 'EAST' ELSE 'WEST' END,
            kyc_status, customer_segment,
            CAST((julianday(?) - julianday(onboarding_date)) / 365.0 AS INTEGER),
            onboarding_date, '9999-12-31', 1
        FROM silver_customers
    """, (today,))
    n = cur.rowcount
    conn.commit()
    conn.close()
    print(f"  -> {n:,} customer dims")


def build_dim_account():
    print("\n[GOLD] Building dim_account...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_dim_account")
    cur.execute("""
        INSERT INTO gold_dim_account
        (account_id, account_type, account_status, open_date, branch_code,
         branch_name, branch_region, is_current)
        SELECT a.account_id, a.account_type, a.account_status, a.open_date,
               a.branch_code, b.branch_name, b.region, 1
        FROM silver_accounts a
        LEFT JOIN silver_branches b ON a.branch_code = b.branch_code
    """)
    n = cur.rowcount
    conn.commit()
    conn.close()
    print(f"  -> {n:,} account dims")


def build_dim_channel_and_category():
    print("\n[GOLD] Building dim_channel + dim_merchant_category...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_dim_channel")
    cur.execute("DELETE FROM gold_dim_merchant_category")

    channels = [
        ("ATM", "ATM Withdrawal", 0),
        ("ONLINE", "Online Banking", 1),
        ("MOBILE", "Mobile App", 1),
        ("BRANCH", "In-Branch", 0),
        ("POS", "Point of Sale", 0),
    ]
    cur.executemany("INSERT INTO gold_dim_channel (channel_code, channel_name, is_digital) VALUES (?,?,?)", channels)

    categories = [
        ("GROCERY","Grocery","Essentials"),("RESTAURANT","Restaurant","Lifestyle"),
        ("FUEL","Fuel","Transport"),("UTILITIES","Utilities","Essentials"),
        ("RETAIL","Retail","Lifestyle"),("ENTERTAINMENT","Entertainment","Lifestyle"),
        ("TRAVEL","Travel","Lifestyle"),("HEALTHCARE","Healthcare","Essentials"),
        ("EDUCATION","Education","Essentials"),("TRANSFER","Transfer","Banking"),
        ("ATM_WITHDRAWAL","ATM Withdrawal","Banking"),("SALARY","Salary","Income"),
    ]
    cur.executemany("INSERT INTO gold_dim_merchant_category (category_code, category_name, category_group) VALUES (?,?,?)", categories)

    conn.commit()
    conn.close()
    print(f"  -> {len(channels)} channels, {len(categories)} categories")


# ---------- Build facts ----------

def build_fact_transactions():
    print("\n[GOLD] Building fact_transactions...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_fact_transactions")

    cur.execute("""
        INSERT INTO gold_fact_transactions
        (transaction_id, date_sk, customer_sk, account_sk, channel_sk, category_sk,
         amount, amount_cad, is_debit, is_credit, is_suspicious)
        SELECT
            t.transaction_id,
            CAST(strftime('%Y%m%d', t.transaction_date) AS INTEGER) AS date_sk,
            dc.customer_sk,
            da.account_sk,
            dch.channel_sk,
            dmc.category_sk,
            t.amount,
            CASE WHEN t.currency = 'CAD' THEN t.amount ELSE t.amount * 1.0 END AS amount_cad,
            CASE WHEN t.transaction_type IN ('DEBIT','FEE')  THEN 1 ELSE 0 END,
            CASE WHEN t.transaction_type IN ('CREDIT','INTEREST') THEN 1 ELSE 0 END,
            t.is_suspicious
        FROM silver_transactions t
        JOIN silver_accounts a   ON t.account_id = a.account_id
        JOIN gold_dim_customer dc ON dc.customer_id = a.customer_id AND dc.is_current = 1
        JOIN gold_dim_account  da ON da.account_id  = t.account_id  AND da.is_current = 1
        JOIN gold_dim_channel  dch ON dch.channel_code = t.channel
        LEFT JOIN gold_dim_merchant_category dmc ON dmc.category_code = t.merchant_category
    """)
    n = cur.rowcount
    conn.commit()
    conn.close()
    print(f"  -> {n:,} transaction facts")


def build_agg_customer_monthly():
    print("\n[GOLD] Building agg_customer_monthly...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM gold_agg_customer_monthly")
    cur.execute("""
        INSERT INTO gold_agg_customer_monthly
        (customer_sk, year_month, total_transactions, total_debit_amount,
         total_credit_amount, net_cashflow, avg_balance, suspicious_txn_count, most_used_channel)
        SELECT
            f.customer_sk,
            substr(d.full_date, 1, 7) AS year_month,
            COUNT(*),
            SUM(CASE WHEN f.is_debit = 1  THEN f.amount_cad ELSE 0 END),
            SUM(CASE WHEN f.is_credit = 1 THEN f.amount_cad ELSE 0 END),
            SUM(CASE WHEN f.is_credit = 1 THEN f.amount_cad ELSE -f.amount_cad END),
            AVG(f.amount_cad),
            SUM(f.is_suspicious),
            ''
        FROM gold_fact_transactions f
        JOIN gold_dim_date d ON f.date_sk = d.date_sk
        GROUP BY f.customer_sk, substr(d.full_date, 1, 7)
    """)
    n = cur.rowcount
    conn.commit()
    conn.close()
    print(f"  -> {n:,} monthly aggregate rows")


def run_gold_build():
    print("=" * 60)
    print("GOLD LAYER BUILD (Star Schema)")
    print("=" * 60)
    build_dim_date()
    build_dim_customer()
    build_dim_account()
    build_dim_channel_and_category()
    build_fact_transactions()
    build_agg_customer_monthly()
    print("\n✓ Gold layer built.")


if __name__ == "__main__":
    run_gold_build()
