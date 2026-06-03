-- =====================================================================
-- BRONZE LAYER: Raw data landing zone
-- Purpose: Land raw data from source systems with minimal transformation
-- Pattern: Schema-on-read, preserves source-of-truth
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS bronze;

-- Raw customer data from core banking system
CREATE TABLE IF NOT EXISTS bronze.raw_customers (
    customer_id           VARCHAR(20),
    first_name            VARCHAR(100),
    last_name             VARCHAR(100),
    date_of_birth         VARCHAR(20),       -- raw string, parsed later
    email                 VARCHAR(150),
    phone                 VARCHAR(30),
    address_line          VARCHAR(200),
    city                  VARCHAR(100),
    province              VARCHAR(50),
    postal_code           VARCHAR(20),
    country               VARCHAR(50),
    kyc_status            VARCHAR(30),
    customer_segment      VARCHAR(30),
    onboarding_date       VARCHAR(20),
    source_system         VARCHAR(50),
    ingestion_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file_name      VARCHAR(200)
);

-- Raw accounts data
CREATE TABLE IF NOT EXISTS bronze.raw_accounts (
    account_id            VARCHAR(30),
    customer_id           VARCHAR(20),
    account_type          VARCHAR(30),       -- CHEQUING, SAVINGS, CREDIT, LOAN, MORTGAGE
    account_status        VARCHAR(20),
    open_date             VARCHAR(20),
    close_date            VARCHAR(20),
    balance               VARCHAR(30),       -- raw string, validated later
    currency              VARCHAR(10),
    branch_code           VARCHAR(20),
    interest_rate         VARCHAR(20),
    credit_limit          VARCHAR(30),
    source_system         VARCHAR(50),
    ingestion_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file_name      VARCHAR(200)
);

-- Raw transactions feed (high volume)
CREATE TABLE IF NOT EXISTS bronze.raw_transactions (
    transaction_id        VARCHAR(40),
    account_id            VARCHAR(30),
    transaction_date      VARCHAR(30),
    transaction_type      VARCHAR(30),       -- DEBIT, CREDIT, TRANSFER, FEE, INTEREST
    amount                VARCHAR(30),
    currency              VARCHAR(10),
    merchant_name         VARCHAR(200),
    merchant_category     VARCHAR(50),
    channel               VARCHAR(30),       -- ATM, ONLINE, MOBILE, BRANCH, POS
    description           VARCHAR(500),
    balance_after         VARCHAR(30),
    source_system         VARCHAR(50),
    ingestion_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file_name      VARCHAR(200)
);

-- Raw branches reference
CREATE TABLE IF NOT EXISTS bronze.raw_branches (
    branch_code           VARCHAR(20),
    branch_name           VARCHAR(150),
    city                  VARCHAR(100),
    province              VARCHAR(50),
    region                VARCHAR(50),
    manager_name          VARCHAR(150),
    open_date             VARCHAR(20),
    source_system         VARCHAR(50),
    ingestion_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file_name      VARCHAR(200)
);

-- Ingestion audit log (governance + lineage)
CREATE TABLE IF NOT EXISTS bronze.ingestion_audit (
    audit_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    source_system         VARCHAR(50),
    table_name            VARCHAR(100),
    source_file_name      VARCHAR(200),
    records_ingested      INTEGER,
    records_rejected      INTEGER,
    ingestion_start       TIMESTAMP,
    ingestion_end         TIMESTAMP,
    status                VARCHAR(20),       -- SUCCESS, FAILED, PARTIAL
    error_message         TEXT,
    executed_by           VARCHAR(50)
);
