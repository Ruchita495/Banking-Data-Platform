-- =====================================================================
-- SILVER LAYER: Cleansed, validated, conformed data
-- Purpose: Apply data quality rules, standardize types, deduplicate
-- Pattern: 3rd Normal Form (3NF) — used by data scientists and analysts
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS silver;

-- Cleansed customer master
CREATE TABLE IF NOT EXISTS silver.customers (
    customer_id           VARCHAR(20)  PRIMARY KEY,
    first_name            VARCHAR(100) NOT NULL,
    last_name             VARCHAR(100) NOT NULL,
    full_name             VARCHAR(200) GENERATED ALWAYS AS (first_name || ' ' || last_name),
    date_of_birth         DATE,
    age                   INTEGER,
    email                 VARCHAR(150),
    phone                 VARCHAR(30),
    address_line          VARCHAR(200),
    city                  VARCHAR(100),
    province              VARCHAR(50),
    postal_code           VARCHAR(20),
    country               VARCHAR(50) DEFAULT 'CA',
    kyc_status            VARCHAR(30) CHECK (kyc_status IN ('VERIFIED','PENDING','REJECTED','EXPIRED')),
    customer_segment      VARCHAR(30) CHECK (customer_segment IN ('RETAIL','PREMIUM','BUSINESS','PRIVATE')),
    onboarding_date       DATE,
    is_active             BOOLEAN DEFAULT TRUE,
    -- Audit columns (data governance)
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    record_updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_system         VARCHAR(50),
    data_quality_score    DECIMAL(4,2)        -- 0.00 to 100.00
);

CREATE INDEX IF NOT EXISTS idx_customers_segment ON silver.customers(customer_segment);
CREATE INDEX IF NOT EXISTS idx_customers_kyc     ON silver.customers(kyc_status);

-- Cleansed accounts
CREATE TABLE IF NOT EXISTS silver.accounts (
    account_id            VARCHAR(30)  PRIMARY KEY,
    customer_id           VARCHAR(20)  NOT NULL,
    account_type          VARCHAR(30)  CHECK (account_type IN ('CHEQUING','SAVINGS','CREDIT','LOAN','MORTGAGE')),
    account_status        VARCHAR(20)  CHECK (account_status IN ('ACTIVE','DORMANT','CLOSED','FROZEN')),
    open_date             DATE NOT NULL,
    close_date            DATE,
    balance               DECIMAL(18,2),
    currency              VARCHAR(10) DEFAULT 'CAD',
    branch_code           VARCHAR(20),
    interest_rate         DECIMAL(6,4),
    credit_limit          DECIMAL(18,2),
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    record_updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_system         VARCHAR(50),
    FOREIGN KEY (customer_id) REFERENCES silver.customers(customer_id)
);

CREATE INDEX IF NOT EXISTS idx_accounts_customer ON silver.accounts(customer_id);
CREATE INDEX IF NOT EXISTS idx_accounts_type     ON silver.accounts(account_type);
CREATE INDEX IF NOT EXISTS idx_accounts_status   ON silver.accounts(account_status);

-- Cleansed transactions (largest table - partitioned by date in production)
CREATE TABLE IF NOT EXISTS silver.transactions (
    transaction_id        VARCHAR(40)  PRIMARY KEY,
    account_id            VARCHAR(30)  NOT NULL,
    transaction_date      TIMESTAMP    NOT NULL,
    transaction_type      VARCHAR(30)  CHECK (transaction_type IN ('DEBIT','CREDIT','TRANSFER','FEE','INTEREST')),
    amount                DECIMAL(18,2) NOT NULL,
    currency              VARCHAR(10),
    merchant_name         VARCHAR(200),
    merchant_category     VARCHAR(50),
    channel               VARCHAR(30) CHECK (channel IN ('ATM','ONLINE','MOBILE','BRANCH','POS')),
    description           VARCHAR(500),
    balance_after         DECIMAL(18,2),
    is_suspicious         BOOLEAN DEFAULT FALSE,  -- AML/fraud flag
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_system         VARCHAR(50),
    FOREIGN KEY (account_id) REFERENCES silver.accounts(account_id)
);

CREATE INDEX IF NOT EXISTS idx_txn_account ON silver.transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_txn_date    ON silver.transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_txn_type    ON silver.transactions(transaction_type);

-- Branch reference
CREATE TABLE IF NOT EXISTS silver.branches (
    branch_code           VARCHAR(20)  PRIMARY KEY,
    branch_name           VARCHAR(150) NOT NULL,
    city                  VARCHAR(100),
    province              VARCHAR(50),
    region                VARCHAR(50),
    manager_name          VARCHAR(150),
    open_date             DATE,
    record_created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_system         VARCHAR(50)
);

-- ===== DATA QUALITY & GOVERNANCE TABLES =====

-- DQ rule definitions (configurable rules engine)
CREATE TABLE IF NOT EXISTS silver.dq_rules (
    rule_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name             VARCHAR(150) NOT NULL,
    table_name            VARCHAR(100),
    column_name           VARCHAR(100),
    rule_type             VARCHAR(50),  -- NOT_NULL, RANGE, REGEX, UNIQUE, REFERENTIAL
    rule_expression       TEXT,
    severity              VARCHAR(20),  -- ERROR, WARNING, INFO
    is_active             BOOLEAN DEFAULT TRUE,
    created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- DQ check results
CREATE TABLE IF NOT EXISTS silver.dq_results (
    result_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id               INTEGER,
    table_name            VARCHAR(100),
    check_timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    records_checked       INTEGER,
    records_passed        INTEGER,
    records_failed        INTEGER,
    pass_rate             DECIMAL(5,2),
    status                VARCHAR(20),  -- PASS, FAIL, WARN
    failure_sample        TEXT,
    FOREIGN KEY (rule_id) REFERENCES silver.dq_rules(rule_id)
);

-- Data lineage (track where every column comes from)
CREATE TABLE IF NOT EXISTS silver.data_lineage (
    lineage_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    target_table          VARCHAR(100),
    target_column         VARCHAR(100),
    source_table          VARCHAR(100),
    source_column         VARCHAR(100),
    transformation_logic  TEXT,
    pipeline_name         VARCHAR(100),
    created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
