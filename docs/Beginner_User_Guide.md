# Smart OOS Investigation Assistant: Beginner Guide

## What This Project Is

The Smart OOS Investigation Assistant is a training app for pharmaceutical Quality Control labs.

In a pharma QC lab, analysts test medicines to make sure they meet approved quality limits. Sometimes a test result falls outside the allowed range. This is called an OOS result.

OOS means Out of Specification.

The app helps a QC analyst investigate the result instead of only saying pass or fail. It asks structured questions, checks possible lab errors, reviews evidence, calculates risk, and generates a professional investigation report.

## Simple Example

Imagine a tablet should contain 98% to 102% of the active ingredient.

The lab result is 94.8%.

That result is below the approved limit, so it is OOS.

In a real pharma company, the analyst cannot simply repeat the test to get a better result. They must investigate why the result failed.

The app helps answer questions like:

- Was the sample weight correct?
- Was the dilution factor correct?
- Was the standard potency entered correctly?
- Was the instrument working properly?
- Was system suitability acceptable?
- Was there a calculation error?
- Was there missing evidence?
- Should QA approve a retest?

## Why This Matters

OOS investigations are important because medicine quality affects patient safety.

If a result fails, there are two broad possibilities:

- The product may really have a quality problem.
- The lab may have made an assignable error.

The app helps organize the Phase 1 laboratory investigation, which focuses on possible laboratory errors.

## Key Terms

## QC

QC means Quality Control. This is the lab team that tests raw materials, packaging materials, and finished medicines.

## GMP

GMP means Good Manufacturing Practice. These are quality rules used in pharma manufacturing to make sure medicines are safe, consistent, and properly documented.

## OOS

OOS means Out of Specification. A result is outside the approved limit.

Example:

- Limit: 98.0% to 102.0%
- Result: 94.8%
- Status: OOS low result

## OOT

OOT means Out of Trend. The result may still be within the allowed limit, but it looks unusual compared with previous batches.

Example:

- Previous batches: about 100%
- Current batch: 98.1%
- Still passing, but unusual enough to review

## Assay

Assay measures how much active drug is present in the product.

Example: A paracetamol tablet should contain close to the labeled amount of paracetamol.

## System Suitability

System suitability checks whether the instrument and method are working properly before sample results are trusted.

## %RSD

%RSD means relative standard deviation. It measures how consistent repeated results are.

High %RSD can mean poor precision, technique issues, or instrument problems.

## Root Cause

Root cause means the most likely reason the problem happened.

Example: The dilution factor was entered incorrectly.

## CAPA

CAPA means Corrective and Preventive Action.

- Corrective action fixes the current issue.
- Preventive action helps stop the issue from happening again.

## QA

QA means Quality Assurance. QA reviews investigations and decides whether retesting, escalation, or closure is justified.

## What The App Does

The app has several major functions:

- Classifies results as within specification, OOS low, or OOS high.
- Screens passing results for possible OOT behavior.
- Shows test-specific Phase 1 investigation questions.
- Checks objective evidence such as worksheets, raw data, audit trails, calibration records, and standard certificates.
- Calculates a risk score.
- Lets users attach evidence file metadata.
- Simulates role-based workflow for Analyst, QC Supervisor, QA Reviewer, and Admin.
- Simulates QA e-signature review.
- Creates CAPA/deviation drafts.
- Saves investigation records in a local SQLite database.
- Generates reports in Markdown, DOCX, PDF, and printable HTML formats.

## Main App Tabs

## Investigation Workspace

This is the main working area.

Use it to enter batch information, test result, specification limits, trend data, checklist answers, evidence status, QA review, and CAPA details.

## QMS Dashboard

This tab summarizes the quality system records.

It shows:

- Total investigations
- OOS records
- OOT records
- E-signed records
- Open CAPA actions
- Recent audit trail events

## Saved History

This tab shows saved investigation records.

You can open a saved report, download it, and review the audit trail.

## Validation Pack

This tab contains validation-style documents:

- User Requirement Specification
- Validation test cases
- Validation summary
- SOP-style user guide
- Learning roadmap

## Learning Map

This tab explains the project structure and what pharma and coding concepts the project teaches.

## How To Use The App

## Step 1: Select A User Role

Use the sidebar to choose a user:

- Analyst
- QC Supervisor
- QA Reviewer
- Admin

Each role represents a different part of the investigation workflow.

For normal data entry, use the Analyst role.

For QA approval and e-signature simulation, use the QA Reviewer role.

## Step 2: Enter Investigation Control Details

In the Investigation Control section, review or enter:

- Investigation ID
- Record status
- Prepared by
- Current role
- QA reviewer
- QA decision

The app automatically creates investigation IDs such as:

OOS-2026-0001

## Step 3: Enter Batch And Result Details

Enter:

- Product name
- Batch number
- QC test
- Method ID
- Analyst
- Instrument ID
- Unit
- Observed result
- Lower specification limit
- Upper specification limit

Example:

- Product: Paracetamol Tablets 500 mg
- Test: Assay
- Result: 94.8%
- Limit: 98.0% to 102.0%

The app will classify the result.

## Step 4: Review OOT Trend Screening

Enter previous passing batch results.

Example:

100.1, 99.8, 100.4, 100.0

The app compares the current result with previous results and shows whether there may be an OOT signal.

## Step 5: Review Result And Trend Signals

The app shows two important signals:

- Result status
- Trend status

Possible result statuses:

- Within specification
- OOS low result
- OOS high result

Possible trend statuses:

- Within trend
- Possible OOT
- OOS takes priority
- Trend not assessed

## Step 6: Complete The Phase 1 Checklist

If the result is OOS or OOT, the app opens an investigation checklist.

For each question, choose:

- Acceptable / verified
- Issue found
- Not checked yet
- Not applicable

If you mark an item as Issue found, the app uses that answer to suggest a possible root cause.

## Step 7: Review Objective Evidence

Mark whether evidence is available.

Evidence examples:

- Analytical worksheet
- Raw instrument data
- Audit trail
- Calibration record
- Standard certificate
- Reagent or solvent log
- Analyst training record
- Supervisor review evidence

Missing evidence increases the investigation risk.

## Step 8: Attach Evidence Files

You can upload supporting files.

This is a training simulation. The app records file metadata such as file name, size, and type.

Examples:

- Chromatogram PDF
- Balance printout
- Calibration certificate
- Worksheet
- Standard COA

## Step 9: Add Notes

Enter:

- Analyst observations
- Immediate actions or containment

Example:

Raw data and sample preparation records retained for QA review.

## Step 10: Create A CAPA Or Deviation Draft

If needed, create a CAPA/deviation draft.

Enter:

- CAPA owner
- Due date
- Status
- Root cause statement
- Corrective action
- Preventive action

Example:

Root cause: Incorrect dilution factor.

Corrective action: Recalculate and document QA-approved correction.

Preventive action: Add second-person verification for dilution calculations.

## Step 11: Apply QA E-Signature Simulation

Switch to a QA Reviewer or Admin role.

Then use the QA Review and E-Signature Simulation section.

Choose:

- Apply QA e-signature
- Signature meaning
- Review rationale
- Password confirmation

This is only a simulation. Do not enter a real password.

## Step 12: Review Investigation Output

The app shows:

- Risk score
- Risk band
- Issues found
- Open gaps
- Probable root cause
- Retest position
- Phase 1 conclusion

## Step 13: Save The Investigation Record

Click Save Investigation Record.

The app saves the investigation to the local database and records audit events.

## Step 14: Download The Report

You can download the report as:

- Markdown
- DOCX
- PDF
- Printable HTML

## How To Explain This Project In An Interview

You can say:

I built a GMP-style OOS and OOT investigation assistant for pharma QC. The app classifies QC results, screens for trend issues, guides analysts through Phase 1 laboratory investigation questions, checks objective evidence, calculates risk, simulates QA review and e-signature, creates CAPA drafts, logs audit events, saves investigation history, and generates structured reports.

## What This Project Shows

Pharma skills:

- OOS investigations
- OOT review
- GMP documentation
- Root cause analysis
- QA review
- CAPA thinking
- Audit trail concepts
- Data integrity awareness

Coding skills:

- Python
- Streamlit
- SQLite
- Rule-based logic
- Report generation
- PDF and DOCX export
- Unit testing
- Dashboard UI design
- Data persistence

## Important Disclaimer

This app is a training and portfolio project.

It is not a validated GMP production system. Real pharmaceutical investigations require approved SOPs, controlled records, QA approval, validated software, and company-specific procedures.

