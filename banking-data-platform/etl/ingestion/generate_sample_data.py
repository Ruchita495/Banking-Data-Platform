"""
================================================================
SAMPLE DATA GENERATOR
================================================================
Generates realistic banking source data (CSV files) that simulate
what would arrive from upstream systems (core banking, card networks,
branch systems) into the Bronze landing zone.

Intentionally includes data quality issues so the ETL pipeline can
demonstrate cleansing logic:
  - Some missing values
  - Some malformed dates
  - Some duplicate transaction IDs
  - Some negative amounts where they shouldn't be
================================================================
"""

import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Reproducible randomness so the project is deterministic
random.seed(42)

OUTPUT_DIR = Path(__file__).parent.parent.parent / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------- Reference data ----------
FIRST_NAMES = ["Aarav","Priya","Liam","Olivia","Noah","Emma","Lucas","Sophia",
               "Ethan","Ava","Mason","Isabella","Logan","Mia","James","Charlotte",
               "Ravi","Anjali","Yuki","Chen","Fatima","Omar","Sofia","Diego"]
LAST_NAMES  = ["Patel","Smith","Brown","Wilson","Taylor","Singh","Khan","Lee",
               "Garcia","Martinez","Anderson","Thomas","Jackson","White","Harris"]
PROVINCES = ["ON","QC","BC","AB","MB","SK","NS","NB","NL","PE"]
CITIES_BY_PROV = {
    "ON": ["Toronto","Ottawa","Windsor","Mississauga","Hamilton"],
    "QC": ["Montreal","Quebec City","Laval","Gatineau"],
    "BC": ["Vancouver","Victoria","Burnaby","Surrey"],
    "AB": ["Calgary","Edmonton","Red Deer"],
    "MB": ["Winnipeg","Brandon"], "SK": ["Saskatoon","Regina"],
    "NS": ["Halifax"], "NB": ["Fredericton","Moncton"],
    "NL": ["St. John's"], "PE": ["Charlottetown"]
}
KYC_STATUSES   = ["VERIFIED","VERIFIED","VERIFIED","PENDING","REJECTED","EXPIRED"]
SEGMENTS       = ["RETAIL","RETAIL","RETAIL","PREMIUM","BUSINESS","PRIVATE"]
ACCOUNT_TYPES  = ["CHEQUING","SAVINGS","CREDIT","LOAN","MORTGAGE"]
CHANNELS       = ["ATM","ONLINE","MOBILE","BRANCH","POS"]
TXN_TYPES      = ["DEBIT","CREDIT","TRANSFER","FEE","INTEREST"]
MERCHANT_CATS  = ["GROCERY","RESTAURANT","FUEL","UTILITIES","RETAIL","ENTERTAINMENT",
                  "TRAVEL","HEALTHCARE","EDUCATION","TRANSFER","ATM_WITHDRAWAL","SALARY"]
MERCHANTS      = ["Loblaws","Tim Hortons","Shell","Bell Canada","Amazon","Cineplex",
                  "Air Canada","Shoppers Drug Mart","University of Toronto","E-Transfer",
                  "ATM","Employer Inc","Walmart","Costco","Petro-Canada"]

# ---------- Generators ----------

def generate_customers(n=200):
    print(f"Generating {n} customers...")
    rows = []
    for i in range(1, n + 1):
        prov = random.choice(PROVINCES)
        first = random.choice(FIRST_NAMES)
        last  = random.choice(LAST_NAMES)
        dob = datetime(1950, 1, 1) + timedelta(days=random.randint(0, 25000))
        onboard = datetime(2015, 1, 1) + timedelta(days=random.randint(0, 3600))

        # Inject DQ issues ~5% of the time
        email = f"{first.lower()}.{last.lower()}{i}@example.ca"
        if random.random() < 0.05:
            email = ""              # missing email
        dob_str = dob.strftime("%Y-%m-%d")
        if random.random() < 0.03:
            dob_str = dob.strftime("%d/%m/%Y")  # wrong format — ETL must handle

        rows.append({
            "customer_id":   f"CUST{i:06d}",
            "first_name":    first,
            "last_name":     last,
            "date_of_birth": dob_str,
            "email":         email,
            "phone":         f"+1-{random.randint(200,999)}-{random.randint(200,999)}-{random.randint(1000,9999)}",
            "address_line":  f"{random.randint(1,9999)} {random.choice(['Main','King','Queen','Bay','Yonge'])} St",
            "city":          random.choice(CITIES_BY_PROV[prov]),
            "province":      prov,
            "postal_code":   f"{random.choice('KLMNPV')}{random.randint(1,9)}{random.choice('ABCEHJKLMNPRSTVXY')} {random.randint(1,9)}{random.choice('ABCEGHJKLMNPRSTVWXYZ')}{random.randint(1,9)}",
            "country":       "CA",
            "kyc_status":    random.choice(KYC_STATUSES),
            "customer_segment": random.choice(SEGMENTS),
            "onboarding_date":  onboard.strftime("%Y-%m-%d"),
            "source_system":    "CORE_BANKING",
        })
    write_csv("customers.csv", rows)
    return rows


def generate_branches(n=15):
    print(f"Generating {n} branches...")
    rows = []
    for i in range(1, n + 1):
        prov = random.choice(PROVINCES)
        rows.append({
            "branch_code":   f"BR{i:04d}",
            "branch_name":   f"{random.choice(CITIES_BY_PROV[prov])} {random.choice(['Main','Downtown','East','West','North'])} Branch",
            "city":          random.choice(CITIES_BY_PROV[prov]),
            "province":      prov,
            "region":        "EAST" if prov in ["ON","QC","NS","NB","NL","PE"] else "WEST",
            "manager_name":  f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            "open_date":     (datetime(2000,1,1) + timedelta(days=random.randint(0,8000))).strftime("%Y-%m-%d"),
            "source_system": "BRANCH_MGMT",
        })
    write_csv("branches.csv", rows)
    return rows


def generate_accounts(customers, branches, accts_per_customer=2):
    print(f"Generating ~{len(customers) * accts_per_customer} accounts...")
    rows = []
    counter = 1
    for cust in customers:
        # Most customers have 1-3 accounts
        n_accts = random.choices([1,2,3,4], weights=[20,50,25,5])[0]
        for _ in range(n_accts):
            acct_type = random.choice(ACCOUNT_TYPES)
            open_date = datetime(2015,1,1) + timedelta(days=random.randint(0, 3600))
            balance = round(random.uniform(-5000, 150000), 2) if acct_type != "MORTGAGE" \
                      else round(random.uniform(-450000, -50000), 2)
            rows.append({
                "account_id":     f"ACC{counter:08d}",
                "customer_id":    cust["customer_id"],
                "account_type":   acct_type,
                "account_status": random.choices(["ACTIVE","DORMANT","CLOSED","FROZEN"], weights=[85,7,5,3])[0],
                "open_date":      open_date.strftime("%Y-%m-%d"),
                "close_date":     "",
                "balance":        str(balance),
                "currency":       "CAD",
                "branch_code":    random.choice(branches)["branch_code"],
                "interest_rate":  f"{random.uniform(0.5, 7.5):.4f}",
                "credit_limit":   str(round(random.uniform(1000, 50000), 2)) if acct_type == "CREDIT" else "",
                "source_system":  "CORE_BANKING",
            })
            counter += 1
    write_csv("accounts.csv", rows)
    return rows


def generate_transactions(accounts, txns_per_account=20):
    print(f"Generating ~{len(accounts) * txns_per_account} transactions...")
    rows = []
    start = datetime(2025, 1, 1)
    end   = datetime(2025, 11, 30)
    span_days = (end - start).days

    for acct in accounts:
        if acct["account_status"] == "CLOSED":
            continue
        n_txns = random.randint(5, txns_per_account * 2)
        running_balance = float(acct["balance"])
        for _ in range(n_txns):
            txn_date = start + timedelta(days=random.randint(0, span_days),
                                          seconds=random.randint(0, 86400))
            txn_type = random.choice(TXN_TYPES)
            amount = round(random.uniform(5, 2500), 2)
            # Make it suspicious sometimes (large amounts, odd channels) — for AML demo
            if random.random() < 0.02:
                amount = round(random.uniform(9500, 50000), 2)

            if txn_type in ["DEBIT", "FEE"]:
                running_balance -= amount
            else:
                running_balance += amount

            # Inject 1% duplicate IDs (DQ test)
            txn_id = str(uuid.uuid4())
            if random.random() < 0.01 and rows:
                txn_id = rows[-1]["transaction_id"]   # duplicate

            rows.append({
                "transaction_id":    txn_id,
                "account_id":        acct["account_id"],
                "transaction_date":  txn_date.strftime("%Y-%m-%d %H:%M:%S"),
                "transaction_type":  txn_type,
                "amount":            str(amount),
                "currency":          "CAD",
                "merchant_name":     random.choice(MERCHANTS),
                "merchant_category": random.choice(MERCHANT_CATS),
                "channel":           random.choice(CHANNELS),
                "description":       f"Transaction {txn_type}",
                "balance_after":     f"{running_balance:.2f}",
                "source_system":     "TXN_FEED",
            })
    write_csv("transactions.csv", rows)
    return rows


def write_csv(filename, rows):
    if not rows:
        return
    path = OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  -> Wrote {len(rows):,} rows to {path}")


if __name__ == "__main__":
    print("=" * 60)
    print("Banking Data Platform - Sample Data Generator")
    print("=" * 60)
    customers = generate_customers(200)
    branches  = generate_branches(15)
    accounts  = generate_accounts(customers, branches)
    generate_transactions(accounts, txns_per_account=25)
    print("\n✓ All sample data generated in:", OUTPUT_DIR)
