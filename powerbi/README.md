# Power BI Desktop setup (Windows)
This folder provides DAX and instructions, not a native PBIX. The `output/powerbi` folder contains 32 generated CSVs. Power BI itself was not available for execution in the build environment; DAX has not been executed in a DAX engine. SQL and Python equivalents were tested. Never publish or upload private borrower data.

1. Install Power BI Desktop from https://www.microsoft.com/en-us/download/details.aspx?id=58494 or Microsoft Store.
2. Open Desktop, choose **Get Data > Text/CSV**, select each required CSV from `output/powerbi`, and choose **Transform Data**. Rename queries to the filename without `.csv`. Use UTF-8, comma delimiter, and confirm decimal values use dot as decimal separator; convert `period` and `observation_date` to Date. Use whole number for year, counts, IDs, MOB; decimal for amounts, ratios and scores; text for keys and statuses. Blank numeric cells represent unavailable data, not zero.
3. Model view: disable automatic relationship detection if necessary and create these single-direction, one-to-many relationships (dimension to fact). Do not join tables on only a shared human-readable label where the grains differ.

| One side | Many side |
|---|---|
| scope[scope_id] | metric[scope_id] |
| scenario[scenario] | v_ecl[scenario] |
| scenario[scenario] | capital_stress[scenario] |
| scenario[scenario] | recovery[scenario] |
| scenario[scenario] | ews[scenario] |
| scenario[scenario] | portfolio_stress[scenario] |
| sector[sector] | loan[sector] |
| loan[loan_id] | loan_observation[loan_id] |
| ml_model[model] | ml_prediction[model] |
| ml_observation[row_id] | ml_prediction[row_id] |
| ml_model[model] | ml_calibration[model] |
| shap_explanation[row_id] | shap_contribution[row_id] |
| application[case_id] | evidence[case_id] |
| application[case_id] | reason[case_id] |
| application[case_id] | application_cashflow[case_id] |
| application[case_id] | audit_event[case_id] |

Other CSVs can be disconnected summary tables. Keep scope filters limited to metrics; do not imply that historical and scenario data are comparable or aggregate the alternative ECL horizons. `v_sector_quality` is already a September snapshot: do not join back to loan fact or use double counts. `ml_fairness`, `ml_drift` and `ml_importance` refer only to the synthetic champion. `pd_metrics` is the distinct Stage 3 dataset. Use separate report pages and clearly label datasets.

4. Add DAX measures from `measures.dax` individually (Modeling > New measure). Set percentage format for ratio measures, 2 decimals for crore, and 4 decimals for model AUC. `ECL 12m Baseline Cr` and `ECL Lifetime Baseline Cr` intentionally ignore scenario and year filters; weighted contributions respect filters and do not renormalize weights. Do not sum EAD over years; each is a conditional snapshot.
5. Build report pages:
- **Corporate**: score, loan ceiling and funding gap cards; annual CFADS vs service chart filtered to DEMO-AA. Separate later snapshot RAROC and ECL cards.
- **ECL**: year by weighted_ecl stacked column, scenario legend, 12-month/lifetime cards. Distinct alternative accounting stage comparison using metric table.
- **Capital**: published and recomputed CET1, reported CRAR; stress CRAR by scenario. Show only historical capital on historical cards.
- **Asset quality**: line chart by period, GNPA/NNPA; NPA movement waterfall; synthetic sector exposure/roll-rate heatmap on separate page.
- **ML**: CV and test AUC clustered column, select single model for Brier and recall; SHAP contribution bars for one synthetic row; calibration and fairness tables.
- **Lending review**: route distribution, application matrix with evidence and reasons; review/audit is a frozen export, not live workflow. No actual approval KPI should remain zero.
6. Save as `FIN360_Module2.pbix` locally. For refresh, run pipeline to a new directory; use Power Query Data Source Settings to point to the new CSVs. Do not overwrite your working audit DB. The CSVs are reporting snapshots; Streamlit review events are written to `output/workflow/demo.sqlite` and do not auto-refresh BI.

## Baseline acceptance targets
CRAR 16.62% published; CET1 15.97% published vs 15.9636% calculated. GNPA 1.20%; NNPA 0.30%; PCR 75.00% published. ECL 1.439190 Cr (12m), 4.217465 Cr (lifetime). Synthetic portfolio 120 accounts, ₹1209.36 Cr exposure and ₹27.74 Cr NPA. Gradient boosting test AUC 0.763587; Brier 0.177042; 10 demo applications, one human-review-only, zero actual decisions, 22 baseline events.

References: https://learn.microsoft.com/en-us/power-bi/guidance/star-schema ; https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-quickstart-learn-dax-basics ; https://learn.microsoft.com/en-us/power-query/connectors/text-csv
