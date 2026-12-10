# FIN360 AI — Module 2 Stage 4 | LGD and EAD

## Scope
This is a scenario laboratory for a hypothetical corporate loan, not a loan offer, observed default, empirically calibrated risk model, regulatory capital calculation or ECL. The original 35 Stage 3 worksheets and 2,516 formulas are preserved. Automotive Axles corporate PD, LGD and EAD remain unestimated; Stage 3's synthetic retail PD is never used. All amounts in the scenario model are INR crore. The source loan was ₹80 crore, amortized over five equal annual payments; conditional default occurs just after the first scheduled payment, so the term principal is ₹64 crore. Actual default timing and payment conduct are unknown. A separate hypothetical ₹40 crore unsecured revolver is added only to demonstrate undrawn exposure, with ₹20 crore drawn before stress. It is not part of the ₹135 crore published rated facilities. There is no actual security or loan utilization confirmation.

## Start on Windows
1. Extract the ZIP to a regular folder. Install Python 3.11 or 3.12 from https://www.python.org/downloads/windows/ if needed. No third-party packages are needed for the analytical engine.
2. Double-click `run_windows.bat` or open Command Prompt in the folder and run:

```
py -3 lgd_ead.py --output output
py -3 -m unittest -v test_model
py -3 lgd_ead.py --workouts data/synthetic_workouts.csv --output output
```

The last command uses only a tiny invented workout fixture. The supplied `output/workout_results.json` is synthetic, not historical borrower data. For a real normalized CSV, use a NEW output folder and the documented mapping below. The command accepts `--rate 0.10` as an illustrative discount rate; choose a methodology-appropriate rate in real work.
3. Open the included Stage 4 master workbook in Excel. Read `S4 Dashboard`, `S4 Facts`, then `S4 Assumptions`, `S4 EAD`, `S4 Recovery`, `S4 Cash Flows`, `S4 Sensitivity`, `S4 Governance` and `S4 Checks`. Blue inputs are assumptions, green formulas are linked to sheets, black formulas are local. Recalculate in Excel after changes. The baseline comparison checks are intentionally frozen; edited inputs need refreshed Python checks before treating a new scenario as validated. The Excel input-validity row flags invalid assumptions; numerical cells may still display results for invalid inputs, so never interpret such a scenario. The Python engine rejects invalid input ranges. The workbook builder uses `artifact_tool`, available in the spreadsheet build environment, not a required dependency for the analytical engine on Windows. The supplied workbook is already built. To rebuild with that environment: `python build_workbook.py --source FIN360_AI_Module_2_Stage_3_PD_Master.xlsx --destination FIN360_AI_Module_2_Stage_4_LGD_EAD_Master.xlsx`. Python scenario defaults match the shipped workbook, but are not automatically read from edited Excel; modify `SCENARIOS` and the function parameters consistently and update frozen checks if changing assumptions. The Python scenario `model()` uses principal-only exposure (zero accrued interest); the `ead()` helper accepts accrued interest and the workbook supports explicit accrued interest inputs. The shipped baseline is zero accrued.

## Step-by-step maths
| Step | Calculation | Base case |
|---|---|---|
| 1 | Principal after scheduled payment = 80 - 80/5 | 64 |
| 2 | Undrawn line = commitment - drawn = 40 - 20 | 20 |
| 3 | Incremental draw = CCF × undrawn = 25% × 20 | 5 |
| 4 | EAD = drawn + incremental draw + accrued interest | Revolver 25; total 89 |
| 5 | Market proxy × (1 - haircut) = 70 × 80% | 56 |
| 6 | Selling costs = stressed price × 5% | 2.8 |
| 7 | Eligible nominal collateral proceeds = max(0, 56 - 2.8 - 5) | 48.2 |
| 8 | Allocate min(term claim, available collateral); residual term claim = 64 - 48.2 | 15.8 |
| 9 | Unsecured term recovery = residual × 20%; revolver recovery = 25 × 20% | 3.16 and 5 |
| 10 | PV of each cash flow = amount / (1 + rate)^years | Collateral 48.2/1.1 = 43.81818 |
| 11 | Term net PV = 48.2/1.1 + 3.16/1.1² - 1/1.1^0.5 | 45.47629 |
| 12 | Revolver net PV = 5/1.1² - .5/1.1^0.5 | 3.65550 |
| 13 | Economic loss = EAD minus net discounted recoveries | 39.86821 combined |
| 14 | LGD = loss / EAD (undefined for zero EAD) | Term 28.9433%; revolver 85.3780%; combined 44.7957% |

Do not average facility LGDs without weighting by EAD. Combined LGD = (term loss + revolving loss)/(term EAD + revolving EAD). Loss above exposure is possible when net discounted recovery is negative because of costs. We preserve economic LGD, not regulatory floors/caps. Selling costs are deducted once before collateral allocation; additional workout costs are separate cash outflows. Prior-ranking claims assumed paid at sale, no other creditor waterfall is modelled. Unsecured term/revolver recoveries assume disjoint allocations; real shared insolvency recoveries require a single enforceable waterfall. No surplus collateral is transferred to the unsecured line. The market proxy ₹70 crore and third-party claims are invented, not inferred from reported PPE. Rate/CCF/haircut shocks are transparent illustrative choices, not estimated from historical evidence. The scenarios are conditional on default, not assigned occurrence probabilities. Stage 5 must separately establish PD, appropriate horizons, accounting discount basis and scenario probabilities before ECL.

## Scenario and sensitivity outputs
`output/scenarios.csv` gives all facility amounts and raw economic LGDs. `output/assumptions.csv` documents the exact Python scenario values. `output/ead_sensitivity.csv`: five initial drawn amounts and five CCFs. `output/lgd_sensitivity.csv`: five haircuts and five collateral collection dates, with residual collection one year later and other base assumptions unchanged. `scenario_results.json` is the same scenario output in JSON. Tests cover exposure limits, accrual, zero undrawn, invalid values, discounting, cap, timing, haircut, loss identity, raw CCF and workout fixture. Observed CCF = (drawn at default - drawn at observation)/(limit at observation - drawn at observation); actual values can exceed 1 or be negative due to overdraw or repayments, and zero undrawn means undefined. The model's hypothetical CCF values are constrained to 0–1, not regulated capital parameters.

## Public-data path and empirical limitations
- Freddie Mac Single-Family Loan-Level Dataset: https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset. The source documents net sales proceeds, mortgage-insurance/non-MI recoveries, expenses and loan performance. Registration and terms apply. Raw observations not acquired here. US mortgage recovery cannot calibrate an Indian manufacturing loan.
- Fannie Mae: https://capitalmarkets.fanniemae.com/credit-risk-transfer/fannie-mae-single-family-loan-performance-data. Mortgage liquidation and recovery proceeds/expenses; registration required. No raw rows acquired.
- UCI 350: https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients. Binary next-month default, not a workout or at-default exposure dataset; Stage 3 actual training still pending.
- Corporate sources: https://www.icra.in/Rating/GetRationalReportFilePdf?Id=140705 (2 February 2026 rating; report text rechecked, screenshot unavailable); https://nsearchives.nseindia.com/corporate/AUTOAXLES_12112026183933_BMOutcome12112026.pdf (inherited Stage 1 source; fresh primary PDF inaccessible); https://www.bazaarwatch.com/announcement/305083/automotive-axles-ltd-appointment (published filing text corroborates interim financial inputs; no new asset valuation).
- Basel CRE36: https://www.bis.org/committees/bcbs/basel-framework/standard/cre/36/inforce/2023-01-01/published/2020-03-27 (economic loss includes discounting and collection costs). Basel CRE32: https://www.bis.org/committees/bcbs/basel-framework/standard/cre/32/inforce/2023-01-01/published/2020-03-27 (risk components; actual regulatory methodology is separate). No Basel or RBI mandated CCF, floor, capital treatment or provisioning result claimed.

### Mapping real recovery observations
`recovery_dataset()` accepts a normalized long-format CSV with `loan_id,ead,closed,years,recovery,cost`. Each row is a dated post-default cash flow (years since default), EAD and closed flag consistent per loan, positive EAD, nonnegative recovery and expense, consistent currency. Supply all cashflows (including zero-recovery completed workouts and costs), deduplicate using underlying transaction identifiers before mapping, ensure recoveries net of prior claims and avoid counting costs twice. Provide a data dictionary, sample definition, source provenance and legal permission. The source-specific transformation from Freddie Mac/Fannie Mae raw layouts is NOT implemented or tested; their cumulative loss fields may not support exact cash-flow timing. Do not manufacture dates or EAD from incomplete records. The reader reports completed-workout default-weighted mean LGD and exposure-weighted mean LGD, and counts excluded open workouts. Excluding incomplete workouts can bias the estimate; a production model needs censoring treatment, recoveries-to-date, mature cohorts and independent validation. No empirical LGD or CCF has been estimated. For actual CCF, collect pre-default snapshot dates, limits, contractual draw availability, default dates, drawn balances on both dates, accrual convention and comparable facility types. Test later cohorts, segment by collateral and product, investigate limit changes and missing data, and assess downturn sensitivity. Do not use only observed survivors or closed workouts without bias analysis. Do not convert real retail/mortgage results into Automotive Axles parameters.

## Model governance and validation
Maintain an independent security valuation, prior liens, enforceability, insurance, valuation dates, lender-confirmed exposure and account history. Model monitoring requires stable cohorts, observed/expected LGD, mean absolute error, bias and recovery timing, realized CCF versus predicted CCF, censoring and data quality. Maintain versioned assumptions, data lineage and human approval. Stage 2 underwriting remains HOLD. The raw LGD model does not estimate PD, expected credit loss, legal recovery or regulatory capital.

## Verified delivery
97/97 new workbook baseline comparisons, 14/14 Python unit tests, 35/35 source sheets and 2,516/2,516 original formulas retained. 44 worksheets, 3,031 formulas, no cached Excel errors or missing numeric caches; XLSX ZIP integrity passed. No real public recovery data execution, no source-specific mortgage importer and no production validation. See `verification.txt` and `test_results.txt`.
