"""Validation and learning document templates for the portfolio project."""

from __future__ import annotations


def user_requirement_specification() -> str:
    return """
## Purpose

The Smart OOS Investigation Assistant shall support training-oriented GMP documentation by guiding analysts through initial Phase 1 OOS and OOT review logic.

## Intended Users

- QC analyst
- QC reviewer or supervisor
- QA reviewer
- Student or fresh graduate learning pharma investigation workflows

## Functional Requirements

- The system shall compare an observed result against lower and upper specification limits.
- The system shall classify results as within specification, OOS low, or OOS high.
- The system shall screen in-specification results for possible OOT behavior using previous batch results.
- The system shall display a Phase 1 checklist based on the selected test type.
- The system shall capture objective evidence review status.
- The system shall calculate a risk score and risk band.
- The system shall generate Markdown, DOCX, PDF, and printable HTML reports.
- The system shall save investigation records with a unique investigation number.
- The system shall store audit-style metadata such as status, creation time, QA reviewer, and QA decision.

## Non-Functional Requirements

- The interface shall be usable by a beginner analyst with minimal training.
- The logic shall be rule-based and explainable.
- The saved records shall remain local to the project workspace.
- The application shall clearly state that it is a training aid, not a validated GMP production system.
"""


def validation_test_cases() -> str:
    return """
## Test Cases

| ID | Scenario | Input | Expected Result |
| --- | --- | --- | --- |
| TC-001 | Passing assay result | 100.0%, limits 98.0-102.0% | Status is within specification |
| TC-002 | Low OOS result | 94.8%, limits 98.0-102.0% | Status is OOS - Low result |
| TC-003 | High OOS result | 104.1%, limits 98.0-102.0% | Status is OOS - High result |
| TC-004 | Invalid limits | Lower limit greater than upper limit | App blocks assessment and shows validation error |
| TC-005 | Assignable error | Dilution factor marked Issue found | Root cause references dilution error and retest may be justified after QA approval |
| TC-006 | Incomplete investigation | Checklist item marked Not checked yet | Retesting not justified yet; investigation incomplete |
| TC-007 | No lab error found | All OOS checklist items acceptable or not applicable | Escalate to QA / Phase 2 |
| TC-008 | Possible OOT | Current passing result differs from previous mean beyond threshold | Trend status is Possible OOT |
| TC-009 | Evidence missing | Evidence item marked missing | Risk score increases and open review gap appears |
| TC-010 | Save record | Click Save investigation | SQLite record is created with unique OOS number |
| TC-011 | Export report | Click Markdown, DOCX, PDF, or HTML download | Downloaded report contains result, checklist, evidence, root cause, and conclusion |
"""


def validation_summary() -> str:
    return """
## Validation Summary

The project includes automated unit tests for result classification, Phase 1 decision logic, OOT screening, test-specific checklist selection, and SQLite persistence. Manual verification should confirm that the UI captures all required fields, generates consistent report text, saves records, and provides readable downloads.

## Known Limitations

- This app is a learning and portfolio tool, not a validated GMP production system.
- Electronic signatures, role-based access control, immutable audit trails, and data integrity controls are simulated only.
- Real retesting decisions require site SOPs, objective evidence, supervisor review, and QA approval.

## Recommended Release Decision

Acceptable for educational demonstration and resume portfolio use after all listed test cases pass.
"""


def sop_user_guide() -> str:
    return """
## SOP-Style User Guide

1. Open the Smart OOS Investigation Assistant.
2. Enter product, batch, method, analyst, instrument, observed result, and specification limits.
3. Review the result classification.
4. Enter previous batch results if OOT screening is required.
5. Complete the Phase 1 checklist for the selected QC test.
6. Mark objective evidence as available, missing, or not applicable.
7. Review risk score, probable root cause, retest position, and conclusion.
8. Save the investigation record.
9. Download the report in the required format.
10. Use the saved history tab for review and portfolio demonstration.
"""


def learning_roadmap() -> str:
    return """
## Learning Roadmap

### Pharma Concepts

- OOS versus OOT
- Phase 1 laboratory investigation
- Assignable laboratory error
- System suitability
- Data integrity and audit trail review
- Retesting justification
- QA review and escalation

### Coding Concepts

- Python dataclasses
- Rule-based decision logic
- Streamlit forms and tabs
- SQLite persistence
- JSON serialization
- DOCX and PDF generation
- Unit testing
- Separation of UI, business logic, storage, and export layers

### Interview Explanation

This project demonstrates how pharma QC investigation logic can be converted into an explainable software workflow. The app does not only classify a result as pass or fail; it asks why a failure may have happened, checks evidence, calculates risk, and generates structured documentation.
"""


def validation_pack() -> list[tuple[str, str]]:
    return [
        ("User Requirement Specification", user_requirement_specification()),
        ("Validation Test Cases", validation_test_cases()),
        ("Validation Summary", validation_summary()),
        ("SOP User Guide", sop_user_guide()),
        ("Learning Roadmap", learning_roadmap()),
    ]

