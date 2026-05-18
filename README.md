# Smart OOS Investigation Assistant

A Streamlit-based pharma QC training app that detects Out of Specification results, screens for Out of Trend signals, guides Phase 1 laboratory investigation checks, calculates investigation risk, saves records, and generates structured reports.

## Advanced Features

- PASS / OOS-low / OOS-high result classification
- OOT screening using previous batch results, absolute threshold, and z-score
- Test-specific Phase 1 checklists for Assay, Dissolution, Content Uniformity, Related Substances, and Water Content
- Objective evidence review for worksheets, raw data, audit trails, calibration, standards, reagents, training, and supervisor review
- Risk score and risk band based on OOS/OOT status, checklist issues, open gaps, and missing evidence
- SQLite saved investigation history with unique `OOS-YYYY-####` investigation numbers
- Audit-style fields: record status, prepared by, QA reviewer, QA decision, created/updated time
- Role-based workflow simulation for Analyst, QC Supervisor, QA Reviewer, and Admin
- QA e-signature simulation with signature meaning and review rationale
- Immutable-style audit event log for saved records, signatures, and CAPA creation
- CAPA/deviation draft builder with owner, due date, status, corrective action, and preventive action
- Evidence attachment metadata capture for supporting files
- QMS dashboard for investigation counts, e-signed records, audit events, and open CAPA actions
- Markdown, DOCX, PDF, and printable HTML report exports
- Built-in validation pack: URS, test cases, validation summary, SOP-style guide, and learning roadmap
- Polished dashboard-style Streamlit UI

## Key Pharma Terms

- **QC**: Quality Control, the lab function that tests materials and finished products.
- **GMP**: Good Manufacturing Practice, the quality system used in regulated pharma manufacturing.
- **OOS**: Out of Specification, meaning a result is outside approved acceptance limits.
- **OOT**: Out of Trend, meaning a result is within limits but unusual compared with previous batches.
- **Phase 1 investigation**: Initial lab review for possible assignable laboratory error.
- **System suitability**: Evidence that the analytical system was fit for use.
- **%RSD**: Relative standard deviation, used to judge repeatability or precision.
- **Assignable error**: A scientifically supported lab error that may justify retesting after QA approval.
- **CAPA**: Corrective and Preventive Action.

## Project Structure

```text
app.py                  Streamlit UI and workflow
src/oos_engine.py       OOS/OOT logic, checklists, risk scoring, report text
src/storage.py          SQLite persistence, investigation IDs, audit events, CAPA records
src/report_export.py    DOCX, PDF, Markdown, and HTML export helpers
src/validation_docs.py  URS, test cases, validation summary, SOP guide
tests/test_oos_engine.py
docs/
requirements.txt
run_app.ps1
```

## Run The App

```bash
pip install -r requirements.txt
streamlit run app.py
```

In this Codex workspace, run:

```powershell
.\run_app.ps1
```

Then open:

```text
http://localhost:8501
```

## Run Tests

```bash
python -m unittest discover -s tests
```

In this Codex workspace:

```powershell
& 'C:\Users\DELL\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -m unittest discover -s tests
```

## Interview Explanation

This project converts pharma QC investigation logic into an explainable software workflow. It does not only say pass or fail; it investigates why a result may have failed, checks objective evidence, evaluates OOT signals, calculates risk, saves investigation records, simulates QA review/e-signature, creates CAPA drafts, and drafts GMP-style documentation.

## Resume Line

Developed a GMP-style OOS/OOT investigation assistant with role-based workflow simulation, Phase 1 root cause checks, evidence review, QA e-signature simulation, audit trail logging, CAPA drafting, risk scoring, saved investigation history, and structured report generation.
