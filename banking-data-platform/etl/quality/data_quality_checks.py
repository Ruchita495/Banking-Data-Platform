"""
================================================================
DATA QUALITY ENGINE
================================================================
Executes the DQ rules stored in silver_dq_rules and writes
results to silver_dq_results.

Demonstrates a configuration-driven approach: rules can be added
without code changes.
================================================================
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from setup_database import get_connection


def run_rule(cur, rule):
    """Execute one DQ rule and return (passed, failed, sample)."""
    rule_id, rule_name, table_name, column_name, rule_type, expression, severity, *_ = rule

    total_sql = f"SELECT COUNT(*) FROM {table_name}"
    cur.execute(total_sql)
    total = cur.fetchone()[0]

    if rule_type == "UNIQUE":
        # Special handling: rule is the aggregate expression
        cur.execute(f"SELECT COUNT(*) - COUNT(DISTINCT {column_name}) FROM {table_name}")
        failed = cur.fetchone()[0]
        passed = total - failed
        sample = ""
    else:
        # All other rule types: expression evaluates per-row
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table_name} WHERE NOT ({expression})")
            failed = cur.fetchone()[0]
            passed = total - failed
            # Sample 3 failures
            cur.execute(f"SELECT {column_name} FROM {table_name} WHERE NOT ({expression}) LIMIT 3")
            sample = "; ".join(str(r[0]) for r in cur.fetchall())
        except Exception as e:
            return None, None, f"RULE_ERROR: {e}"

    return passed, failed, sample


def run_quality_checks():
    print("=" * 60)
    print("DATA QUALITY CHECKS")
    print("=" * 60)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM silver_dq_results")

    cur.execute("SELECT * FROM silver_dq_rules WHERE is_active = 1")
    rules = cur.fetchall()

    summary = {"PASS": 0, "FAIL": 0, "WARN": 0}

    for rule in rules:
        rule_id, rule_name, table_name, column_name, rule_type, expression, severity = rule[:7]
        print(f"\n  Checking: {rule_name}")
        passed, failed, sample = run_rule(cur, rule)

        if passed is None:
            print(f"    ERROR running rule: {sample}")
            continue

        total = passed + failed
        pass_rate = (passed / total * 100) if total else 100.0
        if failed == 0:
            status = "PASS"
        elif severity == "WARNING":
            status = "WARN"
        else:
            status = "FAIL"
        summary[status] += 1

        cur.execute("""
            INSERT INTO silver_dq_results
            (rule_id, table_name, records_checked, records_passed, records_failed,
             pass_rate, status, failure_sample)
            VALUES (?,?,?,?,?,?,?,?)
        """, (rule_id, table_name, total, passed, failed, pass_rate, status, sample))

        status_icon = "✓" if status == "PASS" else ("⚠" if status == "WARN" else "✗")
        print(f"    {status_icon} {status}: {passed:,}/{total:,} passed ({pass_rate:.2f}%)")
        if failed and sample:
            print(f"       sample failures: {sample}")

    conn.commit()
    conn.close()

    print("\n" + "=" * 60)
    print(f"DQ Summary: {summary['PASS']} PASS, {summary['WARN']} WARN, {summary['FAIL']} FAIL")
    print("=" * 60)


if __name__ == "__main__":
    run_quality_checks()
