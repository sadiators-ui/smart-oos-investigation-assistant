# User Requirement Specification

## Purpose

The Smart OOS Investigation Assistant shall support training-oriented GMP documentation by guiding analysts through initial Phase 1 OOS and OOT review logic.

## Intended Users

- QC analyst
- QC reviewer or supervisor
- QA reviewer
- Student or fresh graduate learning pharma investigation workflows

## Functional Requirements

- Compare an observed result against lower and upper specification limits.
- Classify results as within specification, OOS low, or OOS high.
- Screen in-specification results for possible OOT behavior using previous batch results.
- Display a Phase 1 checklist based on selected QC test type.
- Capture objective evidence review status.
- Calculate a risk score and risk band.
- Generate Markdown, DOCX, PDF, and printable HTML reports.
- Save investigation records with a unique investigation number.
- Store audit-style metadata such as status, creation time, QA reviewer, and QA decision.
- Simulate role-based workflow for Analyst, QC Supervisor, QA Reviewer, and Admin.
- Capture QA e-signature meaning and review rationale as a training simulation.
- Log audit-style events when records are saved, signed, or linked to CAPA actions.
- Create CAPA/deviation draft records linked to investigations.
- Capture evidence attachment metadata for supporting files.
- Provide a QMS dashboard for saved records, open CAPA actions, e-signed records, and recent audit events.

## Limitations

This app is a training aid and portfolio project, not a validated GMP production system.
