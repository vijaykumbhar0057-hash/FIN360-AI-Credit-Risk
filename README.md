# FIN360 AI | Credit Risk Intelligence & Digital Lending

**Portfolio project · MBA Finance · Vijay Kumbhar**

An educational credit analytics platform using Automotive Axles as a hypothetical borrower and ICICI Bank's historical disclosures as a separate banking case study. The platform combines corporate appraisal, impairment analytics, capital adequacy, portfolio monitoring, explainable ML research and a simulated human-review workflow.

## What the project demonstrates

| Workstream | Capability |
|---|---|
| Credit appraisal | Diagnostic scorecard, DSCR and indicative loan sizing |
| Credit loss | PD, LGD, EAD and multi-period scenario-weighted ECL |
| Bank capital | CET1, CRAR, RWA, stress scenarios and RAROC |
| Portfolio monitoring | NPA, roll rates, vintage, concentration and early warnings |
| ML research | WOE/logistic regression, trees, random forest, gradient boosting and SHAP |
| Digital lending | Simulated evidence gates, reason codes and hash-chained audit history |
| Analytics engineering | Excel, Python, SQLite, SQL, Power BI and Streamlit |

## Architecture

```mermaid
flowchart LR
  A[Stage 9 cached Excel and synthetic fixtures] --> B[Python ETL and validation]
  B --> C[(Baseline analytics SQLite)]
  C --> D[SQL / Power BI / Streamlit]
  A --> E[Simulated lending workflow]
  E --> F[(Separate review audit DB)]
  U[Historical UCI research] --> T[Stage 3 and 8 training]
  T --> V[Source and metric verification]
  V --> W[(Separate research snapshot)]
  W --> D
```

[Architecture](docs/ARCHITECTURE.md) · [Validation and baseline results](docs/VALIDATION.md) · [Data dictionary](docs/data_dictionary.md) · [Research dataset sources](docs/SOURCES.md)

## Selected financial results

| Metric | Result | Scope |
|---|---:|---|
| Diagnostic score | 74.29 / 100 | Illustrative |
| Moderate DSCR | 0.8532x | Original hypothetical request |
| Diagnostic loan ceiling | ₹38.69 Cr | Original hypothetical request |
| 12-month ECL | ₹1.4392 Cr | Later hypothetical exposure |
| Lifetime ECL | ₹4.2175 Cr | Later hypothetical exposure |
| Reported bank CRAR | 16.62% | Historical consolidated disclosure |
| Reported bank GNPA | 1.20% | Historical standalone customer assets |

The lending model does not estimate actual Automotive Axles PD or approve loans. Later exposure calculations must not be applied to a resized loan without recomputation.

## Genuine historical credit research

Separate training pipelines use UCI Taiwan credit-card default (30,000 observations) and South German Credit (1,000 observations). The owner reports successful local training, validation and integration. Genuine AUC, Brier and other metrics are not supplied here because the local output files have not been independently inspected. The two datasets have different populations and outcomes; neither calibrates corporate PD. Synthetic results remain separate.

## Demo

![Desktop launcher build preview](docs/screenshots/launcher-build-preview.png)

*Original build-environment launcher preview, not a Windows dashboard screenshot.* Add actual, sanitized application and Power BI screenshots using the [screenshot checklist](docs/SCREENSHOTS.md).

## Run locally

The full original Windows installation is required; this source-only portfolio excludes credit records, workbook inputs, trained artefacts, databases and generated outputs. From CMD:

```bat
cd /d C:\FIN360_AI\FIN360_Module2_Final
.venv\Scripts\python.exe -m unittest -v test_platform
.venv\Scripts\python.exe -m unittest -v test_streamlit
.venv\Scripts\python.exe -m streamlit run streamlit_app_uci.py --server.address 127.0.0.1 --server.port 8512
```

Stop the existing Module 2 server first. The upgraded app requires the completed local UCI integration; use `streamlit_app.py` for the original baseline. Do not run both variants against the same review DB. [Original setup guide](docs/original_setup.md). Source-only syntax check: `python tools/check_source.py`.

## Governance & limitations

Historical data, illustrative assumptions and synthetic research are deliberately separated. Audit hashes detect certain edits but are not an immutable ledger. No production authentication, real KYC, regulatory certification or actual lending decisions. See [publication policy](docs/PUBLISHING.md). Native Windows completion is user-reported, and local validation must be repeated before claiming independent verification.
