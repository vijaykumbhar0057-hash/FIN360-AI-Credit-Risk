FIN360 AI | Genuine UCI research integration
==========================================
Extract these files directly into C:\FIN360_AI\FIN360_Module2_Final (not a subfolder).
Stop Streamlit (Ctrl+C) before integration. Close Excel.

1. From CMD:
   cd /d C:\FIN360_AI\FIN360_Module2_Final
   .venv\Scripts\python.exe integrate_uci.py

The script expects local originals under legacy\stage3\data and legacy\stage8\data, and trained output_uci folders. It verifies the source fingerprints against summary.json, expected record counts, 30+20 original validation statuses, held-out AUC/Brier/Gini/means, Stage 8 confusion matrices, champion selection and SHAP additivity. 59 combined checks and 12,800 model-score rows are expected. This does not independently authenticate source provenance or re-run model training.

2. Open the extended dashboard:
   .venv\Scripts\python.exe -m streamlit run streamlit_app_uci.py --server.address 127.0.0.1 --server.port 8501
   Open http://localhost:8501, choose Genuine UCI research. Stop with Ctrl+C.
   The original streamlit_app.py and financial database/workflow remain unchanged.

3. Excel (Windows desktop Excel only; native COM automation not tested in the build environment):
   powershell -NoProfile -ExecutionPolicy Bypass -File import_uci_excel.ps1
   .venv\Scripts\python.exe verify_uci_excel.py
   If automation fails, open source\stage10_master.xlsx, use Save As to create uci_integrated\FIN360_Module2_Genuine_Research_Master.xlsx, then import four CSVs from uci_integrated\excel using Data > Get Data > From Text/CSV. Load each to a new worksheet and name them UCI Datasets, UCI Models, UCI Checks, UCI SHAP. Save and run verification. Never save changes to the source workbook.

4. Power BI Desktop: open a COPY of your existing Module 2 report or start a new report. Import research_dataset.csv, research_model.csv, research_check.csv and optional research_s8_shap_global.csv from uci_integrated\powerbi. Rename queries to filenames without extension. Set dataset_id and model to Text, counts to Whole number, AUC/Brier/Gini/KS and probability rates to Decimal number. Add one-to-many single-direction relationship from research_dataset[dataset_id] to research_model[dataset_id] and research_check[dataset_id]. Other research_s3_* and research_s8_* tables may be separately linked on dataset_id; no joins to corporate credit, synthetic ML or actual bank measures. Use research_measures.dax individually. Add dataset slicer, model slicer, model-by-AUC clustered bar chart, selected AUC/Brier cards, check status table and Stage 8 SHAP bar chart. Format rates as percentages and metrics as decimals. Save report separately. DAX and native Excel/Streamlit execution must be verified locally.

5. Integrated SQLite database: uci_integrated\fin360_uci.sqlite is a reporting snapshot copy of the baseline with additional research tables. Not the live lending review DB. No original files or audit events are modified. Power BI exports only research aggregates, not raw credit records or IDs. No genuine estimates are used for Automotive Axles, ECL or lending decisions.

Do not overwrite an existing integration. Rename streamlit_app_uci.py and run integrate_uci.py --output uci_integrated_v2 to make a new snapshot; pass that folder to import_uci_excel.ps1 -OutputFolder uci_integrated_v2 and verify_uci_excel.py uci_integrated_v2. If an error occurs, stop and retain the full error. Output numbers are calculated from your files and are not prefilled or invented.
