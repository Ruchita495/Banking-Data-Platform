-- =====================================================================
-- REPORTING VIEWS - Used by the Angular dashboard via the API
-- =====================================================================

-- View 1: Customer 360 — everything about a customer in one place
CREATE VIEW IF NOT EXISTS gold.v_customer_360 AS
SELECT
    c.customer_id,
    c.full_name,
    c.customer_segment,
    c.kyc_status,
    c.customer_tenure_years,
    c.province,
    COUNT(DISTINCT a.account_sk)                            AS total_accounts,
    SUM(CASE WHEN a.account_status = 'ACTIVE' THEN 1 ELSE 0 END) AS active_accounts,
    SUM(f.amount_cad)                                       AS lifetime_volume_cad,
    COUNT(f.fact_id)                                        AS total_transactions,
    SUM(f.is_suspicious)                                    AS suspicious_txn_count
FROM gold.dim_customer c
LEFT JOIN gold.dim_account a    ON a.account_sk IN (
        SELECT DISTINCT account_sk FROM gold.fact_transactions WHERE customer_sk = c.customer_sk)
LEFT JOIN gold.fact_transactions f ON f.customer_sk = c.customer_sk
WHERE c.is_current = TRUE
GROUP BY c.customer_id, c.full_name, c.customer_segment, c.kyc_status,
         c.customer_tenure_years, c.province;

-- View 2: Daily transaction summary by channel
CREATE VIEW IF NOT EXISTS gold.v_daily_channel_summary AS
SELECT
    d.full_date,
    ch.channel_name,
    COUNT(f.fact_id)              AS transaction_count,
    SUM(f.amount_cad)             AS total_amount_cad,
    AVG(f.amount_cad)             AS avg_amount_cad,
    SUM(f.is_suspicious)          AS suspicious_count
FROM gold.fact_transactions f
JOIN gold.dim_date d    ON f.date_sk = d.date_sk
JOIN gold.dim_channel ch ON f.channel_sk = ch.channel_sk
GROUP BY d.full_date, ch.channel_name
ORDER BY d.full_date DESC, ch.channel_name;

-- View 3: Segment performance
CREATE VIEW IF NOT EXISTS gold.v_segment_performance AS
SELECT
    c.customer_segment,
    COUNT(DISTINCT c.customer_id)     AS customer_count,
    COUNT(f.fact_id)                  AS transaction_count,
    SUM(f.amount_cad)                 AS total_volume_cad,
    AVG(f.amount_cad)                 AS avg_transaction_cad,
    SUM(f.is_suspicious)              AS suspicious_count
FROM gold.dim_customer c
LEFT JOIN gold.fact_transactions f ON f.customer_sk = c.customer_sk
WHERE c.is_current = TRUE
GROUP BY c.customer_segment;

-- View 4: Top suspicious transactions (AML monitoring)
CREATE VIEW IF NOT EXISTS gold.v_suspicious_transactions AS
SELECT
    f.transaction_id,
    d.full_date         AS transaction_date,
    c.full_name         AS customer_name,
    c.customer_segment,
    a.account_id,
    a.account_type,
    ch.channel_name,
    f.amount_cad,
    mc.category_name
FROM gold.fact_transactions f
JOIN gold.dim_date d              ON f.date_sk     = d.date_sk
JOIN gold.dim_customer c          ON f.customer_sk = c.customer_sk
JOIN gold.dim_account a           ON f.account_sk  = a.account_sk
JOIN gold.dim_channel ch          ON f.channel_sk  = ch.channel_sk
JOIN gold.dim_merchant_category mc ON f.category_sk = mc.category_sk
WHERE f.is_suspicious = 1
ORDER BY d.full_date DESC, f.amount_cad DESC;

-- View 5: Data quality dashboard
CREATE VIEW IF NOT EXISTS silver.v_data_quality_summary AS
SELECT
    r.table_name,
    COUNT(*)                          AS total_checks,
    SUM(CASE WHEN status='PASS' THEN 1 ELSE 0 END) AS passed,
    SUM(CASE WHEN status='FAIL' THEN 1 ELSE 0 END) AS failed,
    AVG(pass_rate)                    AS avg_pass_rate,
    MAX(check_timestamp)              AS last_check
FROM silver.dq_results r
GROUP BY r.table_name;
