# Credit risk architecture

`xlsx_read.py` extracts cached workbook values. `pipeline.py` maps scope, period, source and units into a normalized baseline database; `analytics.py` implements credit and capital sensitivity calculations. SQL reports and Power BI exports read the reporting snapshot. The digital lending workflow writes simulated reviews to a separate database, which is not synchronized into the frozen baseline reporting snapshot.

| Layer | Files | Purpose |
|---|---|---|
| Baseline ETL | xlsx_read.py, pipeline.py | Read cached Excel and archived model results |
| Analytics | analytics.py, legacy/stage3–stage8/ | Credit risk, ECL, Basel, monitoring and ML |
| SQL | sql/schema.sql, sql/reports.sql | Schema, joins and risk reporting |
| Review | legacy/stage9/lending.py | Simulated applications and audit history |
| Research | integrate_uci.py, legacy/stage3/, legacy/stage8/ | Separate genuine output validation and snapshot integration |
| Presentation | streamlit_app.py, streamlit_app_uci.py, powerbi/ | Local dashboard and authored Power BI definitions |
| Quality | test_platform.py, test_streamlit.py, verify_final.py | Local tests and workbook reconciliation |

The genuine research layer adds separately keyed research tables and aggregated Power BI exports. AUC and Brier metrics are recomputed against held-out predictions during local integration. The original baseline and review audit records are retained. The `launcher/` scripts, when present, connect to the original local Module 1 and Module 2 paths rather than bundle applications.
