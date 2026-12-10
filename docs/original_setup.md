# FIN360 AI | Module 2 — Advanced Credit Risk Intelligence & Digital Lending

**Stage 10 final educational deliverable.** Automotive Axles Limited is a real corporate reference, not a real applicant. ICICI Bank is a separate historical banking case. Synthetic data are labelled. No actual default probability, NPA classification, loan sanction or regulatory provision is established for Automotive Axles. This is a local training prototype, not a lender, regulated product, security-audited application or production decision engine.

## 1. Quick start (Windows 10/11)
1. Extract the entire ZIP to a short path such as `C:\FIN360_Module2`. Keep folder structure unchanged.
2. Install 64-bit Python 3.12 from https://www.python.org/downloads/windows/ (include the Python launcher). In Command Prompt, run `py -3.12 --version`.
3. Double-click `setup_windows.bat`. It creates a virtual environment, installs pandas and Streamlit, runs the integration tests and runs the SQL reports. Internet access is necessary for dependency installation. The delivered `output` directory already has an executed baseline; the setup does not overwrite its audit database.
4. Double-click `launch_windows.bat`. If no browser opens, visit http://127.0.0.1:8501 . Do not expose this demo to a public network. Stop it with Ctrl+C in the terminal.
5. Open `source/stage10_master.xlsx` in Excel. The Excel file also ships separately. The exact Stage 9 original is `source/stage9_master.xlsx`.
6. To exercise the genuine Streamlit runtime smoke test, run `.venv\Scripts\python.exe -m unittest -v test_streamlit`. This was not run in the build environment because Streamlit installation was unavailable. See verification report. The dashboard uses existing data and does not train a model on every launch.

### Manual commands
```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest -v test_platform
.venv\Scripts\python.exe run_sql.py
.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```
The ETL and analytics engine uses standard Python only, so it can run without installing Streamlit/pandas. The historical model training scripts use their own archived requirements.

### Reproduce baseline in a fresh output directory
```bat
py -3.12 pipeline.py --workbook source\stage9_master.xlsx --output output_rerun
py -3.12 run_sql.py --db output_rerun\fin360.sqlite --output output_rerun\sql_reports
set FIN360_OUTPUT=%CD%\output_rerun
.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```
Choose a new path each time. Never overwrite an existing review database. Source workbook must have saved, calculated cell caches; no Excel recalculation engine is shipped. The extractor reads XLSX ZIP/XML and checks mapped values. The system is designed for the delivered baseline; checks compare against inherited assumptions, fixed Stage 9 fixtures and archived synthetic diagnostic CSVs. If editing Excel, independently refresh related Python model assumptions, diagnostics, evidence and baseline checks before interpreting output. Changing workbook values alone is not a supported automatic full model refresh. Review events are written to `workflow/demo.sqlite` only; the normalized reporting database and Power BI audit CSV are frozen baseline snapshots. To preserve live review history, back up the workflow DB separately.

## 2. Architecture and source boundaries
```
Stage 9 workbook (cached formula values) + archived Stage 3–9 scripts/outputs
           |                         |
   read_book() + cell map      lending.run() with fictional fixtures
           |                         |
  normalized fin360.sqlite     workflow/demo.sqlite + audit chain
           |                         |
   SQL reports + Power BI CSVs       simulated reviewer actions
           |                         |
           +----- local Streamlit dashboard -----+
```
The analytics database has explicit scope keys for mixed metric records and separate domain tables at distinct grains. Each source metric records sheet/cell, units, scope and source URL or workbook lineage. Source workbook hash is stored in provenance. The detailed public sources and regulatory notes remain in the inherited workbook sheets (Sources and Roadmap, S5 RBI Guide, S6 Rules, S7 Governance, S9 Controls). Stage 10 does not independently update those historical disclosures or regulations. Financial dates are retrospective September 2026 (corporate interim filing released November), not a point-in-time prediction. All regulatory rule examples retain earlier scope and dates; reverify current official rules before any real use.

### Data provenance
- `corp_actual`: public standalone company statements and dated external facility rating. LTM ₹2,405.969 crore revenue, ₹283.43 crore operating EBITDA. Source: https://nsearchives.nseindia.com/corporate/AUTOAXLES_12112026183933_BMOutcome12112026.pdf and ICRA 2 February 2026 https://www.icra.in/Rating/GetRationalReportFilePdf?Id=140705 .
- `corp_diagnostic`: five-year hypothetical original ₹80 crore loan; diagnostic score and incomplete evidence, not a formal assigned rating.
- `corp_snapshot`: later hypothetical ₹64 crore term + ₹20 crore revolver drawn; no actual borrower PD, LGD, EAD or provision. Do not apply results to the ₹38.69 crore resized diagnostic ceiling.
- `bank_capital`: ICICI regulatory consolidated figures from the inherited Pillar 3 and DF-11 disclosure URLs in `S6 Bank Capital`. Reported CET1 15.97% vs recomputation 15.9636%. Do not force the difference away.
- `bank_quality`: ICICI standalone customer-assets figures (not advances-only ratios); published PCR 75% vs 75.55% gross-less-net proxy. Source: https://www.sec.gov/Archives/edgar/data/1103838/000095010326015987/dp255170_6k.htm and presentation https://nsearchives.nseindia.in/corporate/ICICI2022_17102026164525_BSENSE17102026.pdf .
- `pd_lab`: Stage 3 synthetic 12,000-account Taiwan-style fixture, AUC 0.757174; original UCI raw data not accessed. UCI documentation: https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients .
- `ml_lab`: Stage 8 synthetic 6,000-record German-style credit fixture; 1,200 test rows, 4,800 saved scores, 20 SHAP explanations. Actual UCI training pending: https://archive.ics.uci.edu/dataset/573/south+german+credit+update . No regulatory PD or real-world predictive performance established.
- `portfolio`: 120 fictional loan accounts with two matched monthly observations. No actual bank loan data.
- `workflow`: 10 demo applications, nine wholly fictional and one hypothetical real-company example. Consent, KYC/AML, fraud flags and roles are simulated, not actual checks.

## 3. Learn the calculations from scratch
All currency inputs are INR crore, ratios stored as fractions (0.12 = 12%). Do not add different units or data scopes.

| Concept | Step-by-step worked example | Baseline |
|---|---|---|
| EBITDA margin | 283.43 / 2,405.969 | 11.78% |
| Diagnostic score | Earned 52 points / 70 known points × 100; coverage 70/100 | 74.29, 70% |
| DSCR | ₹26.150999 CFADS / (₹16 principal + ₹9.60 interest + ₹2.652 existing service + ₹2.40 revolver interest) | 0.853158x |
| DSCR capacity | Solve 1.50 = 26.150999 / (0.32L + 5.052), so L = (26.150999 / 1.50 − 5.052)/0.32; check all 5 years | ₹38.69375 Cr |
| Funding gap | 130 project cost − 50 contribution − 38.69375 diagnostic debt | ₹41.30625 Cr |
| EAD | 64 term + 20 drawn revolver + 20 undrawn × 25% economic CCF | ₹89 Cr |
| LGD | (89 exposure − 49.1317896 net discounted recovery) / 89 | 44.7957% |
| Marginal PD | Start survival 0.985 × second year hazard 0.017 | 1.6745% |
| Cumulative PD | 1 − (1−0.015)(1−0.017) | 3.1745% after 2 years |
| Annual ECL | Base year-one: 0.015 × 39.8682104 / 1.10 | ₹0.543657 Cr |
| Weighted 12m ECL | 0.60×0.543657 + 0.30×1.871659 + 0.10×5.514982 | ₹1.439190 Cr |
| Weighted lifetime ECL | Sum weighted annual loss across all four default periods; recompute survival | ₹4.217465 Cr |
| Regulatory RWA | 64 + 20 + 20×50% regulatory CCF; ×100% illustrative risk weight | ₹94 Cr |
| Capital allocation | 94 × 12% | ₹11.28 Cr |
| RAROC | (8.4 interest + 0.1 fees − 5.46 funding − 0.63 costs − 1.583109 expected loss) × 75% / 11.28 | 5.49794% |
| Required pricing | (11.28×15%/75% + 5.46 + .63 + 1.583109 − .1)/84 | 11.7013% |
| Bank CRAR | (349821.8 CET1 + 0 AT1 + 14333 Tier 2)/2191374.94 RWA | 16.61764% computed |
| NPA movement | 23847 + 4833 − 3620 − 1592 − 133 | ₹23,335 Cr rounded |
| Synthetic GNPA | 27.74 / 1209.36 | 2.2938% |
| Count roll rate | One of two SMA-2 accounts moves to NPA | 50% |
| Exposure roll rate | ₹16.87 / ₹21.77 exposure rolls into NPA | 77.49% |
| Vintage | 2 of 30 January cohort had first 31+ DPD by MOB 3 | 6.67% |
| HHI | Sum squared sector exposure shares | 0.256427 |
| ML Gini | 2 × 0.76358676 − 1 | 0.527174 |
| ML recall | TP/(TP+FN) = 153/(153+242) | 38.73% |
| ML precision | TP/(TP+FP) = 153/(153+85) | 64.29% |
| SHAP | Background probability plus eight feature contributions | example row 5955: 74.2349% |

The original stages' detailed workbook models and code are retained. For deeper explanations read `legacy/stage3/README.md` through `legacy/stage9/README.md`. These legacy builders expect their original workbook filenames and artifact_tool; they are archived source, not required for Stage 10. For ML retraining, install the relevant archived requirements into a separate environment and use a new output directory. The raw UCI download was unavailable in earlier stages; do not present synthetic results as genuine historical default data. A real-data run requires documented original data, independent validation and scope review. Stage 10 consumes frozen outputs; it does not retrain on every ETL run.

## 4. Dashboard walkthrough (eight pages)
1. **Overview:** explicit source boundaries and headline cards.
2. **Corporate appraisal:** historical metrics, diagnostic score and a live hypothetical year-one cash flow/rate loan-sizing sandbox. The chart displays original saved five-year CFADS/debt service; the sandbox does not edit that baseline chart or later ECL snapshot.
3. **PD/LGD/EAD/ECL:** separate synthetic statistical PD metrics, illustrative conditional recovery scenarios, one-period calculator, and multi-year PD scaling and severe-weight ECL stress. Recalculates marginal PD using survival. No assignment of actual corporate PD.
4. **Basel capital:** separate published/recomputed values, live capital loss/credit-RWA shock with fixed +15% market and +5% operational shocks, three baseline stress cases, later pricing snapshot. Full-buffer target is illustrative and inherited, not current compliance certification.
5. **NPA & early warning:** actual historic bank asset quality and movements, corporate hypothetical EWS, synthetic roll/vintage/migration and stress results.
6. **Machine learning & SHAP:** saved development/test metrics, threshold calculations, calibration and fairness diagnostics, artificial drift, permutation importance and local SHAP. Not an actual credit prediction interface. Champion selected by development CV.
7. **Digital lending review:** choose one of ten demo cases; read evidence and reasons; record independent review, evidence request or return for rework. No approval action. Simulated committee required for >₹50 crore. A review does not change screening outcome; no actual KYC or AML.
8. **Audit & validation:** verify workflow SHA-256 chain and show local event log, display baseline reconciliation results. Local hash chain is not immutable or authenticated.

## 5. SQL from scratch
A table holds records, a primary key identifies one row, and a foreign key links records across tables. For example `loan` has one row per fictional facility and `loan_observation` has one row per loan/date. This avoids duplicating the principal in the historical observations. Joining loans to both dates and summing balances would double count exposure. Always filter the observation date. `sql/schema.sql` builds tables and three views; `sql/reports.sql` contains 15 tested read-only queries using joins, CTEs, aggregation, ranking, `LAG` and window functions. `run_sql.py` runs them in read-only mode and generates result CSVs. The query `SELECT scenario, SUM(weighted_ecl) FROM v_ecl GROUP BY scenario` returns weighted lifetime contribution by scenario, not a new PD estimate. See `powerbi/README.md` for report construction and `powerbi/measures.dax` for DAX expressions. DAX was not executed in a native Power BI runtime; no PBIX file is included.

## 6. Verification, governance and GitHub
- `docs/verification.txt`: final validation totals and structural results.
- `output/validation.json`: row-by-row reconciliations.
- `docs/test_results.txt`: 16 new integration tests. Legacy tests re-executed separately; 96 passed across seven suites.
- `docs/smoke_results.txt`: eight page branches executed against a minimal UI test double; **not a Streamlit runtime test**. `test_streamlit.py` is the native AppTest smoke suite to run locally.
- `docs/sql_results.txt`: all 15 query results generated. No native Power BI test.
- `docs/dashboard_preview.png`: rendered Excel dashboard, not a Streamlit screenshot.
- `.gitignore`: excludes environments, caches, local audit databases and rerun output. The ZIP includes a reproducible fictional baseline database, but it is excluded from git by default. No real personal information should be added. To initialize version control: `git init`, `git add .`, `git status`, `git commit -m "FIN360 Module 2 educational baseline"`. Verify the staged files first. Do not claim deployment or regulatory approval. No repository has been created or published on GitHub.

Security limits: no authentication, encrypted database, live KYC/AML/credit bureau, protected audit store, external anchoring, regulatory approval, actual lending, or personal-data processing. Review roles are fixed simulations. No API keys required. Production would require secured infrastructure, approved credit policy, eligible financial data, independent validation and legal/compliance approval. Do not use this for actual lending.
