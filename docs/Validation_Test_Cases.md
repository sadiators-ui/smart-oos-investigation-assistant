# Validation Test Cases

| ID | Scenario | Input | Expected Result |
| --- | --- | --- | --- |
| TC-001 | Passing assay result | 100.0%, limits 98.0-102.0% | Status is within specification |
| TC-002 | Low OOS result | 94.8%, limits 98.0-102.0% | Status is OOS - Low result |
| TC-003 | High OOS result | 104.1%, limits 98.0-102.0% | Status is OOS - High result |
| TC-004 | Invalid limits | Lower limit greater than upper limit | App blocks assessment and shows validation error |
| TC-005 | Assignable error | Dilution factor marked Issue found | Root cause references dilution error and retest may be justified after QA approval |
| TC-006 | Incomplete investigation | Checklist item marked Not checked yet | Retesting not justified yet; investigation incomplete |
| TC-007 | No lab error found | All OOS checklist items acceptable or not applicable | Escalate to QA or Phase 2 |
| TC-008 | Possible OOT | Current passing result differs from previous mean beyond threshold | Trend status is Possible OOT |
| TC-009 | Evidence missing | Evidence item marked missing | Risk score increases and open review gap appears |
| TC-010 | Save record | Click Save Investigation Record | SQLite record is created with unique OOS number |
| TC-011 | Export report | Download Markdown, DOCX, PDF, or HTML | Report contains result, checklist, evidence, root cause, and conclusion |
| TC-012 | QA e-signature simulation | QA role applies signature with rationale | Signature metadata is saved and audit event is recorded |
| TC-013 | CAPA draft | CAPA checkbox selected with owner/action fields | CAPA action is saved and visible on QMS dashboard |
| TC-014 | Evidence attachment metadata | Upload supporting files | File names, sizes, and types appear in report metadata |
| TC-015 | Role workflow | Switch between Analyst, Supervisor, QA, Admin | UI shows role permissions and appropriate workflow context |
