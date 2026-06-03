-- =====================================================================
-- GOLD LAYER: Business-ready dimensional model (Star Schema)
-- Purpose: Pre-aggregated, denormalized data for BI dashboards & reports
-- Pattern: Kimball star schema — facts surrounded by dimensions
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS gold;

-- ===== DIMENSION TABLES =====

-- Customer dimension (Slowly Changing Dimension Type 2 - tracks history)
CREATE TABLE IF NOT EXISTS gold.dim_customer (
    customer_sk           INTEGER PRIMARY KEY AUTOINCREMENT,  -- surrogate key
    customer_id           VARCHAR(20) NOT NULL,                -- natural key
    full_name             VARCHAR(200),
    age_band              VARCHAR(20),    -- '18-25', '26-35', etc.
    province              VARCHAR(50),
    region                VARCHAR(50),
    kyc_status            VARCHAR(30),
    customer_segment      VARCHAR(30),
    customer_tenure_years INTEGER,
    -- SCD Type 2 columns
    effective_from        DATE,
    effective_to          DATE,
    is_current            BOOLEAN DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_dim_cust_id ON gold.dim_customer(customer_id);
CREATE INDEX IF NOT EXISTS idx_dim_cust_curr ON gold.dim_customer(is_current);

-- Date dimension (essential for time-based analytics)
CREATE TABLE IF NOT EXISTS gold.dim_date (
    date_sk               INTEGER PRIMARY KEY,    -- YYYYMMDD
    full_date             DATE NOT NULL,
    day_of_week           VARCHAR(15),
    day_of_month          INTEGER,
    day_of_year           INTEGER,
    week_of_year          INTEGER,
    month_number          INTEGER,
    month_name            VARCHAR(15),
    quarter               INTEGER,
    year                  INTEGER,
    is_weekend            BOOLEAN,
    is_holiday            BOOLEAN DEFAULT FALSE,
    fiscal_year           INTEGER,
    fiscal_quarter        INTEGER
);

-- Account dimension
CREATE TABLE IF NOT EXISTS gold.dim_account (
    account_sk            INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id            VARCHAR(30) NOT NULL,
    account_type          VARCHAR(30),
    account_status        VARCHAR(20),
    open_date             DATE,
    branch_code           VARCHAR(20),
    branch_name           VARCHAR(150),
    branch_region         VARCHAR(50),
    is_current            BOOLEAN DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_dim_acct_id ON gold.dim_account(account_id);

-- Channel dimension
CREATE TABLE IF NOT EXISTS gold.dim_channel (
    channel_sk            INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_code          VARCHAR(30) UNIQUE,
    channel_name          VARCHAR(50),
    is_digital            BOOLEAN
);

-- Merchant category dimension
CREATE TABLE IF NOT EXISTS gold.dim_merchant_category (
    category_sk           INTEGER PRIMARY KEY AUTOINCREMENT,
    category_code         VARCHAR(50) UNIQUE,
    category_name         VARCHAR(100),
    category_group        VARCHAR(50)
);

-- ===== FACT TABLES =====

-- Fact: Transactions (grain = one row per transaction)
CREATE TABLE IF NOT EXISTS gold.fact_transactions (
    fact_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id        VARCHAR(40) NOT NULL,
    -- Foreign keys to dimensions
    date_sk               INTEGER,
    customer_sk           INTEGER,
    account_sk            INTEGER,
    channel_sk            INTEGER,
    category_sk           INTEGER,
    -- Measures (the numbers we aggregate)
    amount                DECIMAL(18,2),
    amount_cad            DECIMAL(18,2),   -- converted to CAD for reporting
    is_debit              INTEGER,          -- 1 or 0, for SUM aggregation
    is_credit             INTEGER,
    is_suspicious         INTEGER,
    -- Audit
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (date_sk)     REFERENCES gold.dim_date(date_sk),
    FOREIGN KEY (customer_sk) REFERENCES gold.dim_customer(customer_sk),
    FOREIGN KEY (account_sk)  REFERENCES gold.dim_account(account_sk),
    FOREIGN KEY (channel_sk)  REFERENCES gold.dim_channel(channel_sk),
    FOREIGN KEY (category_sk) REFERENCES gold.dim_merchant_category(category_sk)
);

CREATE INDEX IF NOT EXISTS idx_fact_date ON gold.fact_transactions(date_sk);
CREATE INDEX IF NOT EXISTS idx_fact_cust ON gold.fact_transactions(customer_sk);
CREATE INDEX IF NOT EXISTS idx_fact_acct ON gold.fact_transactions(account_sk);

-- Fact: Daily account balance snapshot (grain = one row per account per day)
CREATE TABLE IF NOT EXISTS gold.fact_daily_balance (
    snapshot_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date_sk               INTEGER,
    customer_sk           INTEGER,
    account_sk            INTEGER,
    closing_balance       DECIMAL(18,2),
    available_balance     DECIMAL(18,2),
    credit_utilization    DECIMAL(5,2),
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (date_sk)     REFERENCES gold.dim_date(date_sk),
    FOREIGN KEY (customer_sk) REFERENCES gold.dim_customer(customer_sk),
    FOREIGN KEY (account_sk)  REFERENCES gold.dim_account(account_sk)
);

CREATE INDEX IF NOT EXISTS idx_balance_date ON gold.fact_daily_balance(date_sk);
CREATE INDEX IF NOT EXISTS idx_balance_acct ON gold.fact_daily_balance(account_sk);

-- ===== AGGREGATED / REPORTING TABLES =====

-- Pre-aggregated monthly customer KPIs (speeds up dashboards)
CREATE TABLE IF NOT EXISTS gold.agg_customer_monthly (
    agg_id                INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_sk           INTEGER,
    year_month            VARCHAR(7),       -- '2025-01'
    total_transactions    INTEGER,
    total_debit_amount    DECIMAL(18,2),
    total_credit_amount   DECIMAL(18,2),
    net_cashflow          DECIMAL(18,2),
    avg_balance           DECIMAL(18,2),
    suspicious_txn_count  INTEGER,
    most_used_channel     VARCHAR(30),
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_agg_cust ON gold.agg_customer_monthly(customer_sk);
CREATE INDEX IF NOT EXISTS idx_agg_ym   ON gold.agg_customer_monthly(year_month);
