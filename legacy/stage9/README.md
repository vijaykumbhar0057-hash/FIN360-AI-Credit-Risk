# FIN360 AI | Module 2 Stage 9 — digital lending review laboratory

**Training only.** No loan approval, real identity verification, payments or external reporting. Automotive Axles historical data and hypothetical financing are inherited from Stage 8; ICICI is a separate historical banking case study. All other records are fictional.

## Start on Windows
Install Python 3.11+ (python.org), extract the ZIP, open Command Prompt in this directory. No third-party packages are needed for the analytical workflow.

```
py -3 lending.py --output output_new
py -3 -m unittest -v test_lending
```
Each run needs a fresh output directory to avoid overwriting the audit database. `run_windows.bat` runs the unit tests and asks for a fresh output folder. Open the master XLSX and start with S9 Dashboard. `build_workbook.py` requires the artifact_tool environment, not required to run the Python engine. Pass `--source` and `--destination` for different workbook locations. Python baseline values are frozen; edits to workbook inputs require matching changes to the Python fixtures and refreshing the baseline comparisons. This demo does not accept real personal data. The five-year grid is fixed; changing tenor requires rebuilding the grid and Python model.

## Workflow
1. Onboarding: synthetic application ID, purpose, amount, contribution, hypothetical terms. Consent status is checked before routing; all calculations use public or synthetic nonpersonal information only.
2. Evidence: 10 gates with DEMO VERIFIED, PENDING or REVIEW. This is not a live verification or the original 14-item Stage 1 checklist. For the corporate case only the inherited financial statements have evidence; 9 prototype gates remain open. Actual borrower diagnostic score 74.29 with 70% coverage; formal grade unassigned.
3. AML/fraud: test fixtures simulate duplicate reference, inconsistent documents, destination mismatch, and unresolved AML. Flags mean investigation, never guilt. No live screening, STR filing, or identity database. No person-level sensitive identifiers collected.
4. Appraisal: CFADS / (new term principal + interest + existing service + revolving interest). For a five-year equal-principal loan, annual interest is rate × opening principal. Loan capacity each year = max(0,(CFADS / 1.5 − fixed service)/(1/5 + rate × opening fraction)); take minimum across five years. Diagnostic cap = min(request, project funding gap, 70% project cost, DSCR capacity). If fixed obligations themselves fail, zero capacity is not a valid approval.
5. Corporate moderate case: original ₹80 Cr request, project ₹130 Cr, assumed contribution ₹50 Cr, year-one CFADS ₹26.151 Cr, existing service ₹2.652 Cr, added revolving interest ₹2.4 Cr; DSCR 0.8532x, capacity ₹38.69375 Cr, funding gap ₹41.30625 Cr. Net nominal collateral proxy = max(0,70 × (1−40%) × (1−8%) − 8) = ₹30.64 Cr. Not verified or regulatory CRM. Coverage is 38.3% of request; not a loan-to-value approval. Full project and revolver structure need reappraisal. No recalculation of PD on resize.
6. Decision precedence: missing consent; specialist review; missing evidence; financial rework; independent human review. All reasons retained even if lower-priority. Every actual decision is NONE. Committee above ₹50 Cr is a fictional policy. Reviewer may request evidence, return for rework or acknowledge review only. No approval command.
7. Snapshot: ₹64 Cr term and ₹20 Cr revolver drawn later, ₹20 Cr undrawn. RWA = ₹94 Cr at assumed 50% CCF/100% RW. Allocation = 12% × RWA = ₹11.28 Cr. Stage 5 alternative ECL ₹1.43919 Cr / ₹4.21747 Cr. Stage 6 static RAROC 5.4979%, hurdle rate 11.7013%. These are a DIFFERENT exposure point from the original ₹80 Cr term application; do not transfer to resized credit. Actual PD not estimated. Stage 8 retail ML research excluded.
8. Monitoring: scenario DSCR, margin, DSO and CFADS flags; no actual DPD/NPA. Reassessment, not sanction.
9. Audit: SQLite transactions store application payload and results. Canonical JSON events with UTC timestamps, simulated actor, reason/result and SHA256 hash(previous hash + body). Verify chain; local DB is mutable, complete replacement/truncation is not detected without external anchor. Roles are simulated, not authentication. No personal identity information, encryption, network, immutable storage or production retention enforcement. Do not deploy.

## Sources and dates
- RBI Digital Lending Directions 2025 (May 8; para 17 June 15; para 6 Nov 1): https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=12848
- Commercial Banks Credit Facilities 2025 (Oct 1 2026 update): https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13156
- Commercial Banks KYC 2025 (Nov 27 2026 update): https://rbi.org.in/ScriptS/BS_ViewMasDirections.aspx?id=13141
- Credit Risk Management 2025 (Oct 1 2026 update): https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13153
- Responsible Business Conduct 2025: https://rbi.org.in/SCRIPTs/BS_ViewMasDirections.aspx?id=13140
- Fraud Risk Management 2026 issued July 31: https://rbi.org.in/SCRIPTS/BS_ViewMasDirections.aspx?id=13641
RBI requirements are summarized for training, not legal opinion; confirm full current directions and product applicability. KFS harmonized retail/MSME term-loan requirements do not establish eligibility of this corporate example. Consent, data minimization, direct fund flow, grievance channels, cooling-off and CIC reporting as applicable are production control requirements, not implemented live.

## Use the local console
```
py -3 demo_console.py list
py -3 demo_console.py submit --case DEMO-AA
py -3 demo_console.py show --case DEMO-AA
py -3 demo_console.py review --case DEMO-AA --reviewer committee --note REQUEST_EVIDENCE
py -3 demo_console.py verify
```
Choose a fresh `--db` path for another run, or submit a different fictional case. The console never grants approval. It has no live bank integration. Review and submit are separate simulated operations.
