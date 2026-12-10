# FIN360 AI — Credit Risk Intelligence & Digital Lending

**Module 2 | MBA Finance portfolio | Vijay Kumbhar**

![Domain: Banking](https://img.shields.io/badge/Domain-Banking%20%26%20Risk-174B73) ![Python](https://img.shields.io/badge/Python-Analytics-3776AB) ![ML](https://img.shields.io/badge/ML-Explainable%20Credit%20Research-6B4D9C) ![Power BI](https://img.shields.io/badge/Power%20BI-Reporting-F2C811) ![SQLite](https://img.shields.io/badge/SQLite-SQL-003B57)

[Overview](#project-overview) · [Credit results](#corporate-credit-case) · [ML research](#historical-uci-machine-learning-research) · [Dashboards](#dashboard-gallery) · [Validation](#validation) · [Local demo](#local-demonstration)

## Project overview

An educational credit analytics platform integrating corporate financial appraisal, internal credit scoring, probability of default (PD), loss given default (LGD), exposure at default (EAD), expected credit loss (ECL), bank capital analysis, portfolio monitoring, explainable machine learning and a simulated digital lending review workflow.

Automotive Axles is a **hypothetical corporate borrower**. ICICI Bank's historical disclosures are a separate banking case study. Historical UCI retail credit datasets are used for machine-learning research, not to estimate the company's actual probability of default. Fictional portfolio and lending records remain separate from historical data.

![Genuine historical UCI model performance in Power BI](docs/screenshots/powerbi.png)

*Actual local Power BI export. The single-model KPI cards are blank because no individual dataset and model are selected. The underlying model table contains the reported results.*

## Core capabilities

| Workstream | Implementation |
|---|---|
| Corporate underwriting | Financial and qualitative scorecards, evidence coverage, DSCR and indicative credit sizing |
| Credit loss modelling | PD, LGD, EAD, recovery assumptions, discounting and multi-period scenario-weighted ECL |
| Bank capital and profitability | CET1, CRAR, RWA, stress scenarios and risk-adjusted return on capital (RAROC) |
| Portfolio monitoring | NPA indicators, roll rates, vintage analysis, concentration and early warnings using fictional exposures |
| Historical ML research | WOE/logistic regression, calibration, decision trees, random forest, gradient boosting and SHAP |
| Digital lending | Simulated consent and evidence gates, human review, reason codes and hash-chained audit history |
| Analytics engineering | Excel, Python, SQLite, SQL, Streamlit and Power BI |

## Corporate credit case

The following figures are inherited from the archived baseline model, not estimates of an actual lending facility or an approved sanction.

| Metric | Illustrative result | Scope |
|---|---:|---|
| Diagnostic internal credit score | 74.29/100 | Original appraisal; not an actual credit rating |
| Moderate-scenario DSCR | 0.8532x | Original hypothetical request |
| Diagnostic credit ceiling | ₹38.69 crore | Original request-sizing exercise |
| 12-month expected credit loss | ₹1.4392 crore | Later hypothetical exposure |
| Lifetime expected credit loss | ₹4.2175 crore | Later hypothetical exposure |
| ICICI Bank CRAR | 16.62% | Historical consolidated disclosure |
| ICICI Bank GNPA | 1.20% | Historical standalone disclosure |

**Interpretation:** A DSCR below 1x flags potential repayment capacity pressure. A diagnostic credit ceiling is not a sanction. The later ECL outputs cannot be applied directly to a resized loan without recalculating exposure and other inputs. Reported bank ratios are separate from hypothetical company credit risk and fictional portfolio stress.

The ECL framework uses marginal default probability × exposure × loss severity × discount factor across periods and illustrative macroeconomic scenarios. The IFRS 9/Basel-related analytics are educational, not evidence of regulatory compliance or a current RBI-certified model.

## Historical UCI machine learning research

Two separate historical research datasets are used:

| Dataset | Observations | Target and limitation |
|---|---:|---|
| UCI 350 — Taiwan credit-card default | 30,000 | Next-month default payment; historical retail population |
| UCI 573 — South German Credit | 1,000 | Historical bad-credit label; bad outcomes oversampled; not a 12-month PD |

### Results displayed in the local Power BI export

**Taiwan credit-card research (Stage 3)**

| Variant | Test AUC | Gini | Brier | KS |
|---|---:|---:|---:|---:|
| Raw | 0.7656 | 0.5313 | 0.1381 | 0.4216 |
| Calibrated | 0.7656 | 0.5313 | 0.1382 | 0.4216 |

**South German Credit research (Stage 8)**

| Model | Test AUC | Gini | Brier | KS |
|---|---:|---:|---:|---:|
| Logistic | 0.7789 | 0.5579 | 0.1674 | 0.4548 |
| Decision tree | 0.7175 | 0.4350 | 0.1842 | 0.3571 |
| Random forest | 0.7681 | 0.5362 | 0.1710 | 0.4357 |
| Gradient boosting | 0.7775 | 0.5550 | 0.1647 | 0.4905 |

Metrics are transcribed at four-decimal precision from *FIN360_Genuine_Research.pdf*, page 1. Dataset grouping follows the archived Stage 3/8 architecture. The report scope table on page 2 identifies the calibrated variant for Taiwan and random forest for South German Credit as the selected models. Logistic's higher German test AUC is not a reason to change the development-selected champion using held-out test results.

AUC and Gini assess discrimination; KS measures score-distribution separation; Brier measures probability error on the evaluated sample. The equal raw and calibrated AUC reflects unchanged ranking at the displayed precision. Calibration does not necessarily improve every held-out metric. Do not pool or directly compare the two populations as a single model competition. These scores are not accuracy percentages, causal estimates or operational default rates.

### Explainable AI and governance

The SHAP report presents mean absolute feature contributions for the German development champion. Its displayed leading features include status, duration and credit history. SHAP describes how the fitted model uses features; it does not establish causation, fairness or permission to use them in real underwriting.

![Actual SHAP analysis and validation export](docs/screenshots/machine-learning.png)

*Actual local Power BI export, page 2. The research scope table explicitly states that corporate PD was not estimated. All 59 research checks are shown as passed.*

## Architecture

```mermaid
flowchart LR
    A[Archived Excel and fictional fixtures] --> B[Python ETL and validation]
    B --> C[(Baseline analytics SQLite)]
    A --> D[Simulated lending workflow]
    D --> E[(Separate review audit DB)]
    U[Historical UCI datasets] --> T[Separate Stage 3 and Stage 8 training]
    T --> V[Metric and source checks]
    V --> W[(Research snapshot)]
    C --> R[SQL / Streamlit / Power BI]
    W --> R
```

The baseline and genuine research pipelines preserve their separate data scopes. Audit records are isolated from the baseline analytics database. The platform simulates human review rather than executing real lending decisions.

## Dashboard gallery

The two Power BI images above are direct PNG renderings of the two pages of the genuine research report exported locally. The unfiltered model table and blank single-model cards are retained exactly as exported; use a single dataset and model in the local report to populate those cards.

<details>
<summary><strong>Archived corporate credit overview and appraisal</strong></summary>

![Archived credit overview](docs/screenshots/overview.png)

![Archived corporate credit appraisal](docs/screenshots/credit-appraisal.png)

</details>

<details>
<summary><strong>Archived ECL and bank capital analytics</strong></summary>

![Archived ECL and capital](docs/screenshots/risk-models.png)

</details>

<details>
<summary><strong>Archived synthetic ML and baseline validation</strong></summary>

![Synthetic ML preview](docs/screenshots/synthetic-ml.png)

![Archived baseline validation](docs/screenshots/validation.png)

</details>

The five archived images are rendered previews of original baseline results, not screenshots of the running Windows app or genuine UCI metrics. [Launcher build preview](docs/screenshots/launcher-build-preview.png) is a build-environment illustration.

## Repository structure

```text
FIN360-AI-Credit-Risk/
├── pipeline.py                # ETL and reconciliation
├── analytics.py               # risk analytics
├── streamlit_app.py           # baseline application
├── build_workbook.py          # workbook integration
├── legacy/
│   ├── stage3/                # PD research
│   ├── stage4/                # LGD and EAD
│   ├── stage5/                # ECL
│   ├── stage6/                # bank capital and Basel
│   ├── stage7/                # portfolio monitoring
│   ├── stage8/                # ML and explainability
│   └── stage9/                # lending workflow
├── sql/                       # schemas and reporting queries
├── powerbi/                   # reporting definitions and DAX
├── test_platform.py / test_streamlit.py
├── tools/check_source.py
└── docs/                      # documentation and screenshots
```

Local integration files (such as `integrate_uci.py`, `streamlit_app_uci.py`, `research_measures.dax` and launcher components) are copied by the portfolio kit when present in the original installation.

## Validation

| Check | Evidence |
|---|---|
| Genuine historical research | **59/59** passed (actual local Power BI export, page 2) |
| Baseline ETL reconciliation | 184/184 passed in archived build |
| Excel-to-database mapping | 45/45 passed in archived build |
| Baseline Python tests | 16/16 passed in archived build |
| Inherited Stage 3–9 tests | 96/96 passed in archived build |
| SQL reports | 15 executed in archived build |
| Baseline database | 32 tables |
| Baseline Excel master | 107 worksheets; 8,495 formulas |

The report documents validation outcomes, not an independent rerun or certification. Earlier validation notes describe the pre-export milestone and the archived build. The local exported research report is the evidence for the updated genuine metrics. Full local CSVs, splits, trained artifacts and logs are not independently revalidated here. The CI syntax workflow does not run the full data-dependent suite.

## Local demonstration

This is a **source-only portfolio**. Raw credit records, borrower-level predictions, financial workbooks, trained artifacts, generated databases and saved PBIX files are excluded. Full execution requires the original FIN360 Windows installation, data and configured environment.

Source syntax check from this repository:

```bat
python tools\check_source.py
```

Full local demonstration (Windows CMD):

```bat
cd /d C:\FIN360_AI\FIN360_Module2_Final
.venv\Scripts\python.exe -m unittest -v test_platform
.venv\Scripts\python.exe -m unittest -v test_streamlit
.venv\Scripts\python.exe -m streamlit run streamlit_app_uci.py --server.address 127.0.0.1 --server.port 8512
```

Open `http://127.0.0.1:8512` locally after completing the genuine UCI integration. Stop an existing Module 2 server before starting another; do not run baseline and upgraded variants concurrently against the same audit database. Use `streamlit_app.py` for the original baseline. Open the saved Power BI report from its actual local location. No hosted demo or production loan system is claimed.

## Sources, documentation and limitations

- [Architecture](docs/ARCHITECTURE.md) · [Data dictionary](docs/data_dictionary.md) · [Original setup](docs/original_setup.md)
- [Validation notes](docs/VALIDATION.md) · [Source notes](docs/SOURCES.md) · [Power BI guide](powerbi/README.md) · [Publication policy](docs/PUBLISHING.md)
- [UCI 350 — Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), Yeh (2009).
- [UCI 573 — South German Credit (UPDATE)](https://archive.ics.uci.edu/dataset/573/south+german+credit+update), Grömping (2019).
- Company and bank disclosures and regulatory assumptions are inherited from the original source register; not freshly externally audited for this README. Review dataset terms and attribution before any redistribution.
- No actual corporate PD, actual credit rating, loan approval, real KYC, production authentication or regulatory certification. Audit hashes detect certain changes but are not an immutable ledger. Historical retail scores are not transferred into corporate ECL.

## About this portfolio

**Vijay Kumbhar** — MBA Finance portfolio. Focus areas: credit analysis, banking, financial risk management, financial modelling and analytics.

[GitHub profile](https://github.com/vijaykumbhar0057-hash) · [FIN360 AI Module 1 — Financial Valuation](https://github.com/vijaykumbhar0057-hash/FIN360-AI-Financial-Valuation)

*Educational research only; not a real lending or credit decision service.*
