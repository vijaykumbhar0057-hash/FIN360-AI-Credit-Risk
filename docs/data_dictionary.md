# Database and Power BI data dictionary
One fact row has a defined grain. Amounts: INR crore; probabilities and ratios: fractions; synthetic labels: 1 = bad, 0 = good. Source values are cached and frozen except live simulated review events in workflow database. Table names with `v_` are views exported as CSVs. `scope` identifies boundaries for mixed metric records, but specialized fact tables have their own fixed scope below. Do not join the actual bank data to fictional loans.

| Table / export | Grain | Scope |
|---|---|---|
| scope | scope ID | definitions only |
| scenario | scenario name | shared scenario label, not shared exposure |
| provenance (DB only) | input workbook | SHA-256 |
| metric | metric ID | scope foreign key; source sheet and cell |
| scenario_weight (DB only) | scenario | illustrative ECL |
| ecl_annual (DB only) / v_ecl | scenario × year | later hypothetical corporate exposure |
| recovery | scenario | Stage 4 conditional loss, different discount basis from Stage 5 |
| capital_stress | scenario | illustrative consolidated bank stress |
| ews | scenario | hypothetical corporate original request |
| bank_quality | period | actual standalone customer assets |
| npa_movement | reporting period | actual rounded bank disclosure; periods overlap, never sum periods |
| sector | fictional sector | dimension |
| loan | fictional loan | static principal and cohort |
| loan_observation | fictional loan × date | bucket and DPD |
| v_roll_rate | opening × ending bucket | nonzero matched transition cells; omitted combos zero |
| v_sector_quality | fictional sector | September-only snapshot |
| vintage | cohort × MOB | cumulative 31+ DPD; null unseasoned |
| grade_migration | from × to grade | one-month synthetic transitions |
| portfolio_stress | scenario | fictional portfolio, new default loss not accounting ECL |
| pd_metrics | split × model | synthetic Stage 3 dataset, distinct from Stage 8 |
| ml_model | model name | synthetic Stage 8 held-out metrics |
| ml_observation | row ID | synthetic target and age audit |
| ml_prediction | row ID × model | calibrated sample probability |
| shap_explanation | row ID | synthetic gradient boosting background and prediction |
| shap_contribution | row ID × feature | signed probability-point contribution (fraction) |
| ml_calibration | model × lower bin boundary | synthetic Stage 8 |
| ml_fairness | age group | synthetic champion only |
| ml_drift | comparison | synthetic champion artificial shift |
| ml_importance | feature | synthetic champion permutation AUC drop |
| application | case ID | simulated application decision route, actual_decision always NONE |
| evidence | case × gate | demo status only |
| reason | case × reason code | transparent exceptions |
| application_cashflow | case × year | five-year hypothetical debt service |
| audit_event | sequence number | frozen regenerated baseline 22 events; not live audit |

SQL tables and CSV fields are defined precisely in `sql/schema.sql`; the output `metric.csv` provides detailed source lineage. Application payloads and live hash-chained events are stored in the separate workflow SQLite file, using original Stage 9 schema. Review events are not synchronized back into the reporting database. For native SQL inspection use Python `sqlite3` or a trusted local SQLite browser.
