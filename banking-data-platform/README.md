# Enterprise Banking Data Platform
> **Why this project exists:** It maps directly to a banking requiring Azure / Databricks / ADF / PySpark / Python / SQL / Angular / data governance / ETL development.

## What the project demonstrates

This project shows skill in a single end-to-end build:

| JD Requirement | Where it lives |
|---|---|
| **Python, SQL, ETL development** | `etl/` folder — full pipeline |
| **PySpark, Databricks-style code** | `pyspark_jobs/silver_transform_pyspark.py` |
| **Data modeling (ER + dimensional)** | `sql/schemas/02_silver_layer.sql`, `03_gold_layer.sql` |
| **Medallion architecture (Bronze / Silver / Gold)** | `sql/schemas/` and `data/` |
| **Data quality, profiling, governance** | `etl/quality/data_quality_checks.py` |
| **Data lineage + metadata** | `silver_data_lineage` table, seeded in `setup_database.py` |
| **REST APIs** | `api/app/main.py` (Flask) |
| **Angular front-end** | `frontend/banking-dashboard/` |
| **Agile/DevOps practices** | Git-friendly structure, modular code, docstrings |
| **AML / suspicious transaction detection** | `silver_transform.py` flags + dashboard panel |
| **Code reviews, secure coding** | Parameterized SQL throughout |
| **Documentation** | `docs/` + `README.md` |
