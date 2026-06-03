"""
================================================================
REST API - Banking Data Platform
================================================================
Flask backend exposing the Gold layer to the Angular dashboard.

Endpoints:
  GET /api/health                       - Service health check
  GET /api/kpis                         - Top-line KPIs for dashboard
  GET /api/customers                    - Paginated customer list
  GET /api/customers/<id>               - Customer 360 view
  GET /api/transactions/suspicious      - AML monitoring feed
  GET /api/transactions/by-channel      - Daily channel summary
  GET /api/transactions/by-segment      - Segment performance
  GET /api/transactions/timeseries      - Monthly volume time series
  GET /api/data-quality                 - DQ check results
  GET /api/lineage                      - Data lineage info

================================================================
"""

import sqlite3
import sys
from pathlib import Path
from flask import Flask, jsonify, request # type: ignore

PROJECT_ROOT = Path(__file__).parent.parent.parent
DB_PATH = PROJECT_ROOT / "data" / "banking_dwh.db"

app = Flask(__name__)


# Simple CORS handler (avoids the flask-cors dependency)
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    return response


def query(sql: str, params: tuple = ()) -> list:
    """Run a SELECT and return list of dicts."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ===== Health =====
@app.route("/api/health")
def health():
    return jsonify({"status": "OK", "database": DB_PATH.name})


# ===== KPIs =====
@app.route("/api/kpis")
def kpis():
    customers = query("SELECT COUNT(*) AS c FROM silver_customers WHERE is_active = 1")[0]["c"]
    accounts  = query("SELECT COUNT(*) AS c FROM silver_accounts WHERE account_status = 'ACTIVE'")[0]["c"]
    txns      = query("SELECT COUNT(*) AS c FROM silver_transactions")[0]["c"]
    volume    = query("SELECT COALESCE(SUM(amount_cad), 0) AS v FROM gold_fact_transactions")[0]["v"]
    suspicious = query("SELECT COUNT(*) AS c FROM silver_transactions WHERE is_suspicious = 1")[0]["c"]
    avg_dq    = query("SELECT ROUND(AVG(data_quality_score), 2) AS s FROM silver_customers")[0]["s"]
    return jsonify({
        "active_customers":      customers,
        "active_accounts":       accounts,
        "total_transactions":    txns,
        "total_volume_cad":      round(volume or 0, 2),
        "suspicious_count":      suspicious,
        "avg_data_quality":      avg_dq or 0,
    })


# ===== Customers =====
@app.route("/api/customers")
def customers():
    limit  = int(request.args.get("limit", 50))
    offset = int(request.args.get("offset", 0))
    segment = request.args.get("segment")

    where = ""
    params: tuple = (limit, offset)
    if segment:
        where = "WHERE customer_segment = ?"
        params = (segment, limit, offset)

    rows = query(f"""
        SELECT customer_id, full_name, customer_segment, kyc_status,
               province, data_quality_score, onboarding_date
        FROM silver_customers
        {where}
        ORDER BY customer_id
        LIMIT ? OFFSET ?
    """, params)
    return jsonify({"data": rows, "count": len(rows)})


@app.route("/api/customers/<cust_id>")
def customer_360(cust_id: str):
    base = query("SELECT * FROM silver_customers WHERE customer_id = ?", (cust_id,))
    if not base:
        return jsonify({"error": "not found"}), 404
    accounts = query("SELECT * FROM silver_accounts WHERE customer_id = ?", (cust_id,))
    recent_txns = query("""
        SELECT t.transaction_id, t.transaction_date, t.transaction_type, t.amount,
               t.merchant_name, t.channel, t.is_suspicious
        FROM silver_transactions t
        JOIN silver_accounts a ON t.account_id = a.account_id
        WHERE a.customer_id = ?
        ORDER BY t.transaction_date DESC
        LIMIT 20
    """, (cust_id,))
    return jsonify({"customer": base[0], "accounts": accounts, "recent_transactions": recent_txns})


# ===== Transactions =====
@app.route("/api/transactions/suspicious")
def suspicious_txns():
    rows = query("""
        SELECT t.transaction_id, t.transaction_date, t.amount, t.channel,
               t.merchant_name, t.merchant_category,
               c.full_name AS customer_name, c.customer_segment
        FROM silver_transactions t
        JOIN silver_accounts a  ON t.account_id  = a.account_id
        JOIN silver_customers c ON a.customer_id = c.customer_id
        WHERE t.is_suspicious = 1
        ORDER BY t.transaction_date DESC
        LIMIT 50
    """)
    return jsonify({"data": rows, "count": len(rows)})


@app.route("/api/transactions/by-channel")
def by_channel():
    rows = query("""
        SELECT channel, COUNT(*) AS count,
               ROUND(SUM(amount), 2) AS total_amount,
               ROUND(AVG(amount), 2) AS avg_amount
        FROM silver_transactions
        GROUP BY channel
        ORDER BY count DESC
    """)
    return jsonify({"data": rows})


@app.route("/api/transactions/by-segment")
def by_segment():
    rows = query("""
        SELECT c.customer_segment,
               COUNT(DISTINCT c.customer_id) AS customer_count,
               COUNT(t.transaction_id)       AS transaction_count,
               ROUND(COALESCE(SUM(t.amount), 0), 2) AS total_volume,
               ROUND(COALESCE(AVG(t.amount), 0), 2) AS avg_transaction
        FROM silver_customers c
        LEFT JOIN silver_accounts    a ON a.customer_id = c.customer_id
        LEFT JOIN silver_transactions t ON t.account_id  = a.account_id
        GROUP BY c.customer_segment
        ORDER BY total_volume DESC
    """)
    return jsonify({"data": rows})


@app.route("/api/transactions/timeseries")
def timeseries():
    rows = query("""
        SELECT substr(transaction_date, 1, 7) AS year_month,
               COUNT(*) AS count,
               ROUND(SUM(amount), 2) AS volume,
               SUM(is_suspicious) AS suspicious
        FROM silver_transactions
        GROUP BY substr(transaction_date, 1, 7)
        ORDER BY year_month
    """)
    return jsonify({"data": rows})


# ===== Data Quality =====
@app.route("/api/data-quality")
def data_quality():
    rows = query("""
        SELECT r.rule_name, r.table_name, r.severity,
               res.records_checked, res.records_passed, res.records_failed,
               res.pass_rate, res.status, res.failure_sample,
               res.check_timestamp
        FROM silver_dq_results res
        JOIN silver_dq_rules r ON res.rule_id = r.rule_id
        ORDER BY res.check_timestamp DESC
    """)
    return jsonify({"data": rows})


@app.route("/api/lineage")
def lineage():
    rows = query("""
        SELECT target_table, target_column, source_table, source_column,
               transformation_logic, pipeline_name
        FROM silver_data_lineage
        ORDER BY target_table, target_column
    """)
    return jsonify({"data": rows})


if __name__ == "__main__":
    print(f"Starting API. Database: {DB_PATH}")
    print("Endpoints available at http://localhost:5000/api/...")
    app.run(host="0.0.0.0", port=5000, debug=True)
