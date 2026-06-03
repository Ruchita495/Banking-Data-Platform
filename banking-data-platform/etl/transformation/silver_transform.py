"""
================================================================
SILVER TRANSFORMATION
================================================================
Reads from Bronze, applies data quality rules + cleansing logic,
and writes to Silver tables.

Transformations performed:
  - Parse multiple date formats
  - Cast strings to proper types (DECIMAL, DATE, etc.)
  - Deduplicate transactions
  - Validate referential integrity
  - Flag suspicious transactions for AML monitoring
  - Compute data quality score per customer
  
================================================================
"""

import sys
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from setup_database import get_connection


# ---------- Helper transformations ----------

def parse_date(s):
    """Try multiple date formats — common ETL pattern."""
    if not s or s.strip() == "":
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s.strip(), fmt).date().isoformat()
        except (ValueError, TypeError):
            continue
    return None


def safe_decimal(s):
    """Convert to float, return None on failure."""
    try:
        return float(s) if s and s.strip() else None
    except (ValueError, AttributeError):
        return None


def compute_age(dob_iso):
    if not dob_iso:
        return None
    dob = datetime.fromisoformat(dob_iso).date()
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def compute_dq_score(customer_row):
    """Score 0-100 based on completeness/validity of customer fields."""
    score = 100.0
    if not customer_row.get("email") or "@" not in (customer_row.get("email") or ""):
        score -= 15
    if not customer_row.get("phone"):
        score -= 10
    if not customer_row.get("date_of_birth"):
        score -= 20
    if not customer_row.get("kyc_status") or customer_row["kyc_status"] not in ("VERIFIED","PENDING","REJECTED","EXPIRED"):
        score -= 25
    if not customer_row.get("postal_code"):
        score -= 10
    return max(score, 0.0)


# ---------- Transformations ----------

def transform_customers():
    print("\n[SILVER] Transforming customers...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM silver_customers")

    cur.execute("SELECT * FROM bronze_raw_customers")
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    inserted = 0
    for r in rows:
        dob_iso = parse_date(r["date_of_birth"])
        age = compute_age(dob_iso)
        full_name = f"{r['first_name']} {r['last_name']}"
        dq_score = compute_dq_score(r)

        # Validate KYC status
        kyc = r["kyc_status"] if r["kyc_status"] in ("VERIFIED","PENDING","REJECTED","EXPIRED") else "PENDING"
        seg = r["customer_segment"] if r["customer_segment"] in ("RETAIL","PREMIUM","BUSINESS","PRIVATE") else "RETAIL"

        cur.execute("""
            INSERT OR REPLACE INTO silver_customers
            (customer_id, first_name, last_name, full_name, date_of_birth, age, email, phone,
             address_line, city, province, postal_code, country, kyc_status, customer_segment,
             onboarding_date, is_active, source_system, data_quality_score)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            r["customer_id"], r["first_name"], r["last_name"], full_name, dob_iso, age,
            r["email"] or None, r["phone"], r["address_line"], r["city"], r["province"],
            r["postal_code"], r["country"] or "CA", kyc, seg,
            parse_date(r["onboarding_date"]), 1, r["source_system"], dq_score
        ))
        inserted += 1

    conn.commit()
    conn.close()
    print(f"  -> {inserted:,} customers transformed")


def transform_accounts():
    print("\n[SILVER] Transforming accounts...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM silver_accounts")

    cur.execute("""
        SELECT a.* FROM bronze_raw_accounts a
        WHERE EXISTS (SELECT 1 FROM silver_customers c WHERE c.customer_id = a.customer_id)
    """)   # referential integrity filter
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    inserted = 0
    skipped = 0
    for r in rows:
        balance = safe_decimal(r["balance"])
        if balance is None:
            skipped += 1
            continue
        cur.execute("""
            INSERT OR REPLACE INTO silver_accounts
            (account_id, customer_id, account_type, account_status, open_date, close_date,
             balance, currency, branch_code, interest_rate, credit_limit, source_system)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            r["account_id"], r["customer_id"], r["account_type"], r["account_status"],
            parse_date(r["open_date"]), parse_date(r["close_date"]) if r["close_date"] else None,
            balance, r["currency"], r["branch_code"], safe_decimal(r["interest_rate"]),
            safe_decimal(r["credit_limit"]), r["source_system"]
        ))
        inserted += 1

    conn.commit()
    conn.close()
    print(f"  -> {inserted:,} accounts transformed ({skipped} skipped due to invalid balance)")


def transform_transactions():
    """Deduplicate and flag suspicious transactions."""
    print("\n[SILVER] Transforming transactions (with dedup + AML flagging)...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM silver_transactions")

    # Pull deduplicated rows — keep first occurrence per transaction_id
    cur.execute("""
        SELECT * FROM bronze_raw_transactions
        WHERE rowid IN (
            SELECT MIN(rowid) FROM bronze_raw_transactions GROUP BY transaction_id
        )
        AND transaction_id IS NOT NULL AND transaction_id != ''
        AND EXISTS (SELECT 1 FROM silver_accounts s WHERE s.account_id = bronze_raw_transactions.account_id)
    """)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]

    inserted = 0
    rejected = 0
    suspicious = 0
    for r in rows:
        amount = safe_decimal(r["amount"])
        if amount is None or amount <= 0:
            rejected += 1
            continue

        # AML rules: flag transactions over $10,000 OR ATM > $3,000
        is_suspicious = (
            amount >= 10000
            or (r["channel"] == "ATM" and amount >= 3000)
        )
        if is_suspicious:
            suspicious += 1

        cur.execute("""
            INSERT INTO silver_transactions
            (transaction_id, account_id, transaction_date, transaction_type, amount, currency,
             merchant_name, merchant_category, channel, description, balance_after,
             is_suspicious, source_system)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            r["transaction_id"], r["account_id"], r["transaction_date"], r["transaction_type"],
            amount, r["currency"], r["merchant_name"], r["merchant_category"], r["channel"],
            r["description"], safe_decimal(r["balance_after"]),
            1 if is_suspicious else 0, r["source_system"]
        ))
        inserted += 1

    conn.commit()
    conn.close()
    print(f"  -> {inserted:,} transactions transformed")
    print(f"     {rejected} rejected (invalid amount), {suspicious} flagged suspicious")


def transform_branches():
    print("\n[SILVER] Transforming branches...")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM silver_branches")
    cur.execute("""
        INSERT INTO silver_branches
        (branch_code, branch_name, city, province, region, manager_name, open_date, source_system)
        SELECT branch_code, branch_name, city, province, region, manager_name,
               open_date, source_system
        FROM bronze_raw_branches
    """)
    n = cur.rowcount
    conn.commit()
    conn.close()
    print(f"  -> {n:,} branches transformed")


def run_silver_transformation():
    print("=" * 60)
    print("SILVER LAYER TRANSFORMATION")
    print("=" * 60)
    transform_customers()
    transform_branches()
    transform_accounts()
    transform_transactions()
    print("\n✓ Silver transformation complete.")


if __name__ == "__main__":
    run_silver_transformation()
