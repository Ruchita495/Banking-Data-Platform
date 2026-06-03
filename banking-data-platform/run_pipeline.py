"""
================================================================
MASTER ETL PIPELINE ORCHESTRATOR
================================================================
Runs the entire data pipeline end-to-end:
  1. Initialize database
  2. Generate sample data
  3. Bronze ingestion (raw landing)
  4. Silver transformation (cleansing + DQ)
  5. Gold build (dimensional model)
  6. Data quality checks
================================================================
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "etl"))
sys.path.insert(0, str(PROJECT_ROOT / "etl" / "ingestion"))
sys.path.insert(0, str(PROJECT_ROOT / "etl" / "transformation"))
sys.path.insert(0, str(PROJECT_ROOT / "etl" / "quality"))

from etl.setup_database import init_database, seed_dq_rules, seed_lineage
from etl.ingestion.generate_sample_data import (
    generate_customers, generate_branches, generate_accounts, generate_transactions
)
from etl.ingestion.bronze_ingestion import run_bronze_ingestion
from etl.transformation.silver_transform import run_silver_transformation
from etl.transformation.gold_build import run_gold_build
from etl.quality.data_quality_checks import run_quality_checks


def run_pipeline():
    start = datetime.now()
    print("\n" + "█" * 70)
    print("█  BANKING DATA PLATFORM — END-TO-END PIPELINE")
    print("█  Started:", start.isoformat())
    print("█" * 70)

    print("\n>>> STEP 1/6: Initialize database & metadata")
    init_database()
    seed_dq_rules()
    seed_lineage()

    print("\n>>> STEP 2/6: Generate sample source data")
    customers = generate_customers(200)
    branches  = generate_branches(15)
    accounts  = generate_accounts(customers, branches)
    generate_transactions(accounts, txns_per_account=25)

    print("\n>>> STEP 3/6: Bronze ingestion (raw landing)")
    run_bronze_ingestion()

    print("\n>>> STEP 4/6: Silver transformation (cleansing + DQ)")
    run_silver_transformation()

    print("\n>>> STEP 5/6: Gold layer build (dimensional model)")
    run_gold_build()

    print("\n>>> STEP 6/6: Data quality checks")
    run_quality_checks()

    end = datetime.now()
    print("\n" + "█" * 70)
    print(f"█  PIPELINE COMPLETE — Duration: {(end - start).total_seconds():.1f}s")
    print("█" * 70)


if __name__ == "__main__":
    run_pipeline()
