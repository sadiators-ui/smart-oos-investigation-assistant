from __future__ import annotations

from dataclasses import asdict
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.oos_engine import (
    ANSWER_LABELS,
    EVIDENCE_ITEMS,
    EVIDENCE_LABELS,
    TestResult,
    analyze_investigation,
    analyze_trend,
    classify_result,
    generate_report,
    get_checklist_for_test,
    grouped_checklist,
    parse_historical_results,
)
from src.report_export import (
    build_docx_report,
    build_pdf_report,
    build_printable_html_report,
    combined_markdown_pack,
    markdown_file_bytes,
)
from src.storage import (
    dashboard_stats,
    get_investigation,
    init_db,
    list_audit_events,
    list_capa_actions,
    list_investigations,
    next_investigation_id,
    next_capa_id,
    save_audit_event,
    save_capa_action,
    save_investigation,
    summarize_for_table,
)
from src.validation_docs import (
    learning_roadmap,
    sop_user_guide,
    user_requirement_specification,
    validation_pack,
    validation_summary,
    validation_test_cases,
)


st.set_page_config(
    page_title="Smart OOS Investigation Assistant",
    layout="wide",
)


TEST_OPTIONS = [
    "Assay",
    "Dissolution",
    "Content Uniformity",
    "Related Substances",
    "Water Content",
    "Other",
]


STATUS_COLORS = {
    "PASS": "#0f766e",
    "OOS_LOW": "#b42318",
    "OOS_HIGH": "#b42318",
}

USERS = {
    "Ayesha Khan": "Analyst",
    "Bilal Ahmed": "QC Supervisor",
    "Sara Malik": "QA Reviewer",
    "Admin User": "Admin",
}

ROLE_PERMISSIONS = {
    "Analyst": ["Create draft", "Attach evidence", "Submit to supervisor"],
    "QC Supervisor": ["Review checklist", "Request correction", "Forward to QA"],
    "QA Reviewer": ["QA decision", "E-sign review", "Approve retest/escalation"],
    "Admin": ["All workflow actions", "Master data simulation", "System oversight"],
}


def main() -> None:
    init_db()
    inject_css()

    if "draft_investigation_id" not in st.session_state:
        st.session_state.draft_investigation_id = next_investigation_id()

    with st.sidebar:
        current_user = render_sidebar()

    st.markdown(
        """
        <div class="app-header">
          <div>
            <div class="eyebrow">GMP-style training system</div>
            <h1>Smart OOS Investigation Assistant</h1>
            <p>Phase 1 lab checks, OOT screening, evidence review, risk scoring, saved records, and report generation.</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    workspace_tab, qms_tab, history_tab, validation_tab, learning_tab = st.tabs(
        ["Investigation Workspace", "QMS Dashboard", "Saved History", "Validation Pack", "Learning Map"]
    )

    with workspace_tab:
        render_workspace(current_user)

    with qms_tab:
        render_qms_dashboard()

    with history_tab:
        render_history()

    with validation_tab:
        render_validation_pack()

    with learning_tab:
        render_learning_map()


def render_sidebar() -> dict[str, str]:
    st.markdown("### Smart OOS")
    st.caption("Portfolio-grade QC investigation assistant")
    st.divider()

    st.markdown("### Session User")
    user_name = st.selectbox("User", list(USERS.keys()))
    role = USERS[user_name]
    st.caption(f"Role: {role}")
    with st.expander("Role permissions", expanded=False):
        for permission in ROLE_PERMISSIONS[role]:
            st.markdown(f"- {permission}")
    st.divider()

    stats = dashboard_stats()
    st.metric("Saved records", stats["total"])
    st.metric("OOS records", stats["oos"])
    st.metric("OOT signals", stats["oot"])
    st.metric("High/Critical risk", stats["high_risk"])
    st.metric("E-signed records", stats["signed"])
    st.metric("Open CAPA", stats["capa_open"])
    st.divider()

    st.markdown("### QC Glossary")
    st.markdown(
        """
        **OOS**: Out of Specification.  
        **OOT**: Out of Trend.  
        **Phase 1**: Lab error review.  
        **Assignable error**: Evidence-backed lab cause.  
        **CAPA**: Corrective and preventive action.
        """
    )
    st.info("Training app only. Real GMP decisions require approved SOPs and QA approval.")
    return {"name": user_name, "role": role}


def render_workspace(current_user: dict[str, str]) -> None:
    render_workflow_strip(current_user)
    admin = render_admin_panel(current_user)
    test_result = render_result_form()
    assessment = classify_result_or_stop(test_result)
    trend_assessment, historical_results = render_trend_panel(test_result)

    render_result_signal(assessment, trend_assessment)
    render_trend_chart(test_result, historical_results, trend_assessment)

    investigation_needed = assessment.is_oos or trend_assessment.is_oot
    checklist = get_checklist_for_test(test_result.test_name)
    responses = render_checklist(checklist, disabled=not investigation_needed)
    evidence_responses = render_evidence_review(disabled=not investigation_needed)
    attached_files = render_file_upload_metadata(disabled=not investigation_needed)
    observations, immediate_actions = render_notes()
    capa = render_capa_builder(assessment, trend_assessment)

    analysis = analyze_investigation(
        assessment=assessment,
        responses=responses,
        evidence_responses=evidence_responses,
        checklist=checklist,
        trend_assessment=trend_assessment,
    )

    investigation_id = st.session_state.draft_investigation_id
    e_signature = render_esignature_panel(current_user, admin)
    report = generate_report(
        test_result=test_result,
        assessment=assessment,
        responses=responses,
        evidence_responses=evidence_responses,
        analysis=analysis,
        observations=observations,
        immediate_actions=immediate_actions,
        investigation_date=date.today(),
        investigation_id=investigation_id,
        record_status=admin["record_status"],
        prepared_by=admin["prepared_by"],
        qa_reviewer=admin["qa_reviewer"],
        qa_decision=admin["qa_decision"],
        checklist=checklist,
        trend_assessment=trend_assessment,
    )
    report = append_quality_sections(report, current_user, e_signature, attached_files, capa)

    render_analysis_and_exports(
        investigation_id=investigation_id,
        test_result=test_result,
        assessment=assessment,
        trend_assessment=trend_assessment,
        analysis=analysis,
        responses=responses,
        evidence_responses=evidence_responses,
        attached_files=attached_files,
        e_signature=e_signature,
        capa=capa,
        current_user=current_user,
        admin=admin,
        report=report,
    )


def render_workflow_strip(current_user: dict[str, str]) -> None:
    st.markdown(
        f"""
        <div class="workflow-strip">
          <div><span>1</span><strong>Analyst Draft</strong><small>Create, investigate, attach evidence</small></div>
          <div><span>2</span><strong>Supervisor Review</strong><small>Challenge root cause and completeness</small></div>
          <div><span>3</span><strong>QA Decision</strong><small>E-sign, approve retest, or escalate</small></div>
          <div><span>4</span><strong>CAPA Follow-up</strong><small>Corrective and preventive actions</small></div>
          <div class="active-role"><strong>{current_user["role"]}</strong><small>{current_user["name"]}</small></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_admin_panel(current_user: dict[str, str]) -> dict[str, str]:
    with st.container(border=True):
        st.subheader("Investigation Control")
        col_1, col_2, col_3, col_4 = st.columns([0.9, 1.1, 1.1, 1.1], gap="medium")
        with col_1:
            st.text_input("Investigation ID", value=st.session_state.draft_investigation_id, disabled=True)
            status_options = ["Draft", "Submitted", "Supervisor Reviewed", "QA Reviewed", "Closed"]
            default_status = {"Analyst": 0, "QC Supervisor": 2, "QA Reviewer": 3, "Admin": 0}[current_user["role"]]
            record_status = st.selectbox("Record status", status_options, index=default_status)
        with col_2:
            prepared_by = st.text_input("Prepared by", value=current_user["name"])
            st.text_input("Current role", value=current_user["role"], disabled=True)
        with col_3:
            qa_reviewer = st.text_input(
                "QA reviewer",
                value=current_user["name"] if current_user["role"] in {"QA Reviewer", "Admin"} else "Pending",
            )
        with col_4:
            qa_decision = st.selectbox(
                "QA decision",
                [
                    "Pending QA review",
                    "Additional information required",
                    "Retest approved",
                    "Escalate to Phase 2",
                    "Closed as lab error",
                ],
            )
    return {
        "record_status": record_status,
        "prepared_by": prepared_by,
        "qa_reviewer": qa_reviewer,
        "qa_decision": qa_decision,
    }


def render_result_form() -> TestResult:
    with st.container(border=True):
        st.subheader("Batch And Result Details")

        details_col, result_col = st.columns([1.05, 0.95], gap="large")

        with details_col:
            product_name = st.text_input("Product name", value="Paracetamol Tablets 500 mg")
            batch_no = st.text_input("Batch number", value="PT-026-001")
            test_name = st.selectbox("QC test", TEST_OPTIONS)
            method_id = st.text_input("Method ID / SOP", value="QC-HPLC-ASSAY-001")

        with result_col:
            analyst = st.text_input("Analyst", value="Analyst A")
            instrument = st.text_input("Instrument ID", value="HPLC-01")
            unit = st.selectbox("Unit", ["%", "mg/tablet", "ppm", "AU", "Other"])
            observed_result = st.number_input("Observed result", value=94.8, step=0.1, format="%.4f")

            limit_col_1, limit_col_2 = st.columns(2)
            with limit_col_1:
                lower_limit = st.number_input("Lower specification limit", value=98.0, step=0.1, format="%.4f")
            with limit_col_2:
                upper_limit = st.number_input("Upper specification limit", value=102.0, step=0.1, format="%.4f")

    return TestResult(
        product_name=product_name,
        batch_no=batch_no,
        test_name=test_name,
        method_id=method_id,
        analyst=analyst,
        instrument=instrument,
        observed_result=observed_result,
        lower_limit=lower_limit,
        upper_limit=upper_limit,
        unit=unit,
    )


def classify_result_or_stop(test_result: TestResult):
    try:
        return classify_result(
            observed_result=test_result.observed_result,
            lower_limit=test_result.lower_limit,
            upper_limit=test_result.upper_limit,
            unit=test_result.unit,
        )
    except ValueError as exc:
        st.error(str(exc))
        st.stop()


def render_trend_panel(test_result: TestResult):
    with st.container(border=True):
        st.subheader("OOT Trend Screening")
        col_1, col_2, col_3 = st.columns([1.5, 0.75, 0.75], gap="medium")
        with col_1:
            historical_raw = st.text_area(
                "Previous passing batch results",
                value="100.1, 99.8, 100.4, 100.0",
                height=86,
            )
        with col_2:
            absolute_threshold = st.number_input(
                f"Absolute OOT threshold ({test_result.unit})",
                value=1.5,
                min_value=0.0,
                step=0.1,
                format="%.3f",
            )
        with col_3:
            z_threshold = st.number_input(
                "Z-score threshold",
                value=2.0,
                min_value=0.0,
                step=0.1,
                format="%.3f",
            )

    try:
        historical_results = parse_historical_results(historical_raw)
    except ValueError:
        st.error("Previous batch results must be numbers separated by commas.")
        st.stop()

    trend = analyze_trend(
        observed_result=test_result.observed_result,
        historical_results=historical_results,
        lower_limit=test_result.lower_limit,
        upper_limit=test_result.upper_limit,
        unit=test_result.unit,
        absolute_threshold=absolute_threshold,
        z_threshold=z_threshold,
    )
    return trend, historical_results


def render_trend_chart(test_result: TestResult, historical_results: list[float], trend_assessment) -> None:
    if not historical_results:
        return

    chart_rows = [
        {"Batch": f"Previous {index + 1}", "Result": value, "Type": "Historical"}
        for index, value in enumerate(historical_results)
    ]
    chart_rows.append({"Batch": "Current", "Result": test_result.observed_result, "Type": "Current"})
    chart_data = pd.DataFrame(chart_rows)

    with st.container(border=True):
        st.subheader("Trend Visualization")
        st.line_chart(chart_data, x="Batch", y="Result", color="Type", height=260)
        col_1, col_2, col_3 = st.columns(3)
        col_1.metric("Lower spec", f"{test_result.lower_limit:g}{test_result.unit}")
        col_2.metric("Upper spec", f"{test_result.upper_limit:g}{test_result.unit}")
        col_3.metric("Trend count", trend_assessment.historical_count)


def render_result_signal(assessment, trend_assessment) -> None:
    result_color = STATUS_COLORS.get(assessment.status_code, "#0f766e")
    trend_class = "warning" if trend_assessment.is_oot else "ok"

    st.markdown(
        f"""
        <div class="signal-grid">
          <div class="signal-card">
            <span class="signal-label">Result status</span>
            <strong style="color:{result_color};">{assessment.status_label}</strong>
            <p>{assessment.summary}</p>
          </div>
          <div class="signal-card">
            <span class="signal-label">Trend status</span>
            <strong class="{trend_class}">{trend_assessment.status_label}</strong>
            <p>{trend_assessment.summary}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_checklist(checklist, disabled: bool) -> dict[str, str]:
    st.subheader("Phase 1 Investigation Checklist")
    if disabled:
        st.success("No OOS or OOT signal was detected. The investigation checklist is marked not applicable.")
        return {item.id: "not_applicable" for item in checklist}

    responses: dict[str, str] = {}
    answer_options = list(ANSWER_LABELS.keys())
    answer_labels = [ANSWER_LABELS[key] for key in answer_options]

    groups = grouped_checklist(checklist=checklist)
    for category, items in groups.items():
        with st.expander(category, expanded=category in {"Sample preparation", "Instrument and method"}):
            for item in items:
                selected_label = st.radio(
                    item.question,
                    answer_labels,
                    index=2,
                    horizontal=True,
                    help=item.why_it_matters,
                    key=f"answer_{item.id}",
                )
                selected_key = answer_options[answer_labels.index(selected_label)]
                responses[item.id] = selected_key

                if selected_key == "issue":
                    st.warning(f"{item.issue_label}. {item.recommendation}")

    return responses


def render_evidence_review(disabled: bool) -> dict[str, str]:
    st.subheader("Objective Evidence Review")
    if disabled:
        return {item.id: "not_applicable" for item in EVIDENCE_ITEMS}

    evidence_responses: dict[str, str] = {}
    evidence_options = list(EVIDENCE_LABELS.keys())
    evidence_labels = [EVIDENCE_LABELS[key] for key in evidence_options]

    with st.container(border=True):
        for item in EVIDENCE_ITEMS:
            col_1, col_2 = st.columns([1.2, 1.0], gap="large")
            with col_1:
                st.markdown(f"**{item.label}**")
                st.caption(item.why_it_matters)
            with col_2:
                selected_label = st.radio(
                    item.category,
                    evidence_labels,
                    index=1,
                    horizontal=True,
                    key=f"evidence_{item.id}",
                    label_visibility="collapsed",
                )
                evidence_responses[item.id] = evidence_options[evidence_labels.index(selected_label)]
    return evidence_responses


def render_file_upload_metadata(disabled: bool) -> dict[str, dict[str, object]]:
    st.subheader("Evidence Attachments")
    if disabled:
        st.info("Evidence upload is available when an OOS or OOT signal is detected.")
        return {}

    uploaded_files = st.file_uploader(
        "Attach supporting evidence files",
        accept_multiple_files=True,
        help="Training simulation: stores file metadata in the investigation record, not validated GMP file control.",
    )
    file_metadata = {
        file.name: {"name": file.name, "size": file.size, "type": file.type or "unknown"}
        for file in uploaded_files
    }
    if file_metadata:
        st.success(f"{len(file_metadata)} evidence file(s) attached to the draft record.")
    return file_metadata


def render_capa_builder(assessment, trend_assessment) -> dict[str, str]:
    st.subheader("Deviation / CAPA Builder")
    should_recommend = assessment.is_oos or trend_assessment.is_oot
    with st.container(border=True):
        create_capa = st.checkbox("Create CAPA/deviation draft for this investigation", value=should_recommend)
        if not create_capa:
            return {}

        col_1, col_2, col_3 = st.columns(3)
        with col_1:
            owner = st.text_input("CAPA owner", value="QC Supervisor")
        with col_2:
            due_date = st.date_input("Due date", value=date.today() + timedelta(days=30))
        with col_3:
            status = st.selectbox("CAPA status", ["Open", "In progress", "Effectiveness check", "Closed"])

        root_cause = st.text_area("Root cause statement", value="Potential laboratory investigation finding requires documented corrective/preventive action.", height=75)
        corrective_action = st.text_area("Corrective action", value="Review objective evidence, correct identified lab error, and document QA-approved decision.", height=75)
        preventive_action = st.text_area("Preventive action", value="Add second-person verification and analyst refresher training for the affected workflow.", height=75)

    return {
        "owner": owner,
        "due_date": due_date.isoformat(),
        "status": status,
        "root_cause": root_cause,
        "corrective_action": corrective_action,
        "preventive_action": preventive_action,
    }


def render_notes() -> tuple[str, str]:
    st.subheader("Narrative Notes")
    note_col, action_col = st.columns(2, gap="large")
    with note_col:
        observations = st.text_area(
            "Analyst observations",
            value="Assay result was lower than specification. No visible sample abnormality observed.",
            height=125,
        )
    with action_col:
        immediate_actions = st.text_area(
            "Immediate actions / containment",
            value="Raw data and sample preparation records retained for QA review.",
            height=125,
        )
    return observations, immediate_actions


def render_esignature_panel(current_user: dict[str, str], admin: dict[str, str]) -> dict[str, str | bool]:
    st.subheader("QA Review And E-Signature Simulation")
    allowed = current_user["role"] in {"QA Reviewer", "Admin"}
    with st.container(border=True):
        if not allowed:
            st.info("Only QA Reviewer or Admin role can e-sign in this training workflow.")
            return {"signed": False, "signer": "", "role": current_user["role"], "meaning": "", "reason": ""}

        col_1, col_2 = st.columns([0.7, 1.3], gap="large")
        with col_1:
            sign = st.checkbox("Apply QA e-signature")
            password = st.text_input("Password confirmation", type="password", help="Simulation only. Do not enter a real password.")
        with col_2:
            meaning = st.selectbox(
                "Signature meaning",
                ["QA review completed", "Retest approved", "Escalation to Phase 2 approved", "Closure approved"],
            )
            reason = st.text_area("Review rationale", value=f"QA decision: {admin['qa_decision']}", height=90)

        valid = sign and len(password) >= 4
        if sign and not valid:
            st.warning("Enter at least 4 characters to simulate password confirmation.")
        if valid:
            st.success("E-signature simulation is ready to be saved with this record.")
        return {
            "signed": valid,
            "signer": current_user["name"] if valid else "",
            "role": current_user["role"],
            "meaning": meaning if valid else "",
            "reason": reason if valid else "",
            "signed_at": date.today().isoformat() if valid else "",
        }


def render_analysis_and_exports(
    investigation_id: str,
    test_result: TestResult,
    assessment,
    trend_assessment,
    analysis,
    responses,
    evidence_responses,
    attached_files,
    e_signature,
    capa,
    current_user,
    admin,
    report: str,
) -> None:
    st.subheader("Investigation Output")

    metric_col_1, metric_col_2, metric_col_3, metric_col_4 = st.columns(4)
    metric_col_1.metric("Risk score", f"{analysis.risk_score}/100")
    metric_col_2.metric("Risk band", analysis.risk_band)
    metric_col_3.metric("Issues found", len(analysis.issue_items))
    metric_col_4.metric("Open gaps", len(analysis.gap_items) + analysis.evidence_gap_count)

    with st.container(border=True):
        st.markdown("**Probable root cause**")
        st.write(analysis.probable_root_cause)
        st.markdown("**Retest position**")
        st.write(analysis.retest_decision)
        st.markdown("**Phase 1 conclusion**")
        st.write(analysis.phase1_conclusion)

    save_col, dl_col = st.columns([0.7, 1.3], gap="large")
    with save_col:
        if st.button("Save Investigation Record", type="primary", use_container_width=True):
            saved_id = save_current_record(
                investigation_id=investigation_id,
                test_result=test_result,
                assessment=assessment,
                trend_assessment=trend_assessment,
                analysis=analysis,
                responses=responses,
                evidence_responses=evidence_responses,
                attached_files=attached_files,
                e_signature=e_signature,
                capa=capa,
                current_user=current_user,
                admin=admin,
                report=report,
            )
            st.success(f"Saved as {saved_id}")
            st.session_state.draft_investigation_id = next_investigation_id()

    with dl_col:
        render_download_buttons(investigation_id, report)

    with st.expander("Generated report preview", expanded=True):
        st.markdown(report)


def save_current_record(
    investigation_id: str,
    test_result: TestResult,
    assessment,
    trend_assessment,
    analysis,
    responses,
    evidence_responses,
    attached_files,
    e_signature,
    capa,
    current_user,
    admin,
    report: str,
) -> str:
    record = {
        "investigation_id": investigation_id,
        "record_status": admin["record_status"],
        "product_name": test_result.product_name,
        "batch_no": test_result.batch_no,
        "test_name": test_result.test_name,
        "method_id": test_result.method_id,
        "analyst": test_result.analyst,
        "instrument": test_result.instrument,
        "observed_result": test_result.observed_result,
        "lower_limit": test_result.lower_limit,
        "upper_limit": test_result.upper_limit,
        "unit": test_result.unit,
        "result_status": assessment.status_label,
        "result_direction": assessment.direction,
        "trend_status": trend_assessment.status_label,
        "risk_level": analysis.risk_level,
        "risk_score": analysis.risk_score,
        "risk_band": analysis.risk_band,
        "probable_root_cause": analysis.probable_root_cause,
        "phase1_conclusion": analysis.phase1_conclusion,
        "retest_decision": analysis.retest_decision,
        "prepared_by": admin["prepared_by"],
        "qa_reviewer": admin["qa_reviewer"],
        "qa_decision": admin["qa_decision"],
        "responses": responses,
        "evidence": evidence_responses,
        "attached_files": attached_files,
        "e_signature": e_signature,
        "capa": capa,
        "current_user": current_user["name"],
        "user_role": current_user["role"],
        "trend": asdict(trend_assessment),
        "report_markdown": report,
    }
    saved_id = save_investigation(record)
    save_audit_event(
        investigation_id=saved_id,
        actor=current_user["name"],
        role=current_user["role"],
        action=f"Saved investigation as {admin['record_status']}",
        reason=admin["qa_decision"],
        new_value=f"Risk {analysis.risk_score}/100; {analysis.risk_level}",
    )
    if e_signature.get("signed"):
        save_audit_event(
            investigation_id=saved_id,
            actor=current_user["name"],
            role=current_user["role"],
            action="Applied QA e-signature simulation",
            reason=str(e_signature.get("reason", "")),
            new_value=str(e_signature.get("meaning", "")),
        )
    if capa:
        capa_id = save_capa_action({"investigation_id": saved_id, **capa})
        save_audit_event(
            investigation_id=saved_id,
            actor=current_user["name"],
            role=current_user["role"],
            action=f"Created CAPA draft {capa_id}",
            reason=capa.get("root_cause", ""),
            new_value=capa.get("status", "Open"),
        )
    return saved_id


def append_quality_sections(report: str, current_user: dict[str, str], e_signature: dict, attached_files: dict, capa: dict) -> str:
    lines = [report, "", "## Workflow And Data Integrity Simulation"]
    lines.append(f"- Current user: {current_user['name']} ({current_user['role']})")
    if e_signature.get("signed"):
        lines.append(f"- E-signature: {e_signature['signer']} ({e_signature['role']}) - {e_signature['meaning']}")
        lines.append(f"- Signature rationale: {e_signature['reason']}")
    else:
        lines.append("- E-signature: Not applied.")

    lines.extend(["", "## Attached Evidence Files"])
    if attached_files:
        for file in attached_files.values():
            lines.append(f"- {file['name']} ({file['type']}, {file['size']} bytes)")
    else:
        lines.append("- No evidence file metadata attached.")

    lines.extend(["", "## CAPA / Deviation Draft"])
    if capa:
        lines.append(f"- Owner: {capa['owner']}")
        lines.append(f"- Due date: {capa['due_date']}")
        lines.append(f"- Status: {capa['status']}")
        lines.append(f"- Root cause: {capa['root_cause']}")
        lines.append(f"- Corrective action: {capa['corrective_action']}")
        lines.append(f"- Preventive action: {capa['preventive_action']}")
    else:
        lines.append("- No CAPA/deviation draft created.")
    return "\n".join(lines)


def render_download_buttons(investigation_id: str, report: str) -> None:
    col_1, col_2, col_3, col_4 = st.columns(4)
    file_base = investigation_id.lower().replace("-", "_")
    with col_1:
        st.download_button(
            "Markdown",
            data=markdown_file_bytes(report),
            file_name=f"{file_base}_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with col_2:
        st.download_button(
            "DOCX",
            data=build_docx_report(report),
            file_name=f"{file_base}_report.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )
    with col_3:
        st.download_button(
            "PDF",
            data=build_pdf_report(report),
            file_name=f"{file_base}_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with col_4:
        st.download_button(
            "Printable HTML",
            data=build_printable_html_report(report),
            file_name=f"{file_base}_report.html",
            mime="text/html",
            use_container_width=True,
        )


def render_history() -> None:
    st.subheader("Saved Investigation History")
    stats = dashboard_stats()
    col_1, col_2, col_3, col_4 = st.columns(4)
    col_1.metric("Total", stats["total"])
    col_2.metric("OOS", stats["oos"])
    col_3.metric("OOT", stats["oot"])
    col_4.metric("High/Critical", stats["high_risk"])

    records = list_investigations()
    if not records:
        st.info("No saved records yet. Save an investigation from the workspace tab.")
        return

    st.dataframe(summarize_for_table(records), use_container_width=True, hide_index=True)
    selected_id = st.selectbox("Open saved report", [record["investigation_id"] for record in records])
    selected = get_investigation(selected_id)
    if not selected:
        st.warning("Selected investigation could not be loaded.")
        return

    with st.container(border=True):
        st.markdown(f"**{selected['investigation_id']}**")
        st.write(
            f"{selected['product_name']} | Batch {selected['batch_no']} | "
            f"{selected['test_name']} | Risk {selected['risk_score']}/100"
        )
        st.caption(f"Created {selected['created_at']} | Updated {selected['updated_at']}")
        render_download_buttons(selected["investigation_id"], selected["report_markdown"])
        with st.expander("Saved report", expanded=False):
            st.markdown(selected["report_markdown"])
        with st.expander("Audit trail", expanded=True):
            audit_events = list_audit_events(selected["investigation_id"])
            if audit_events:
                st.dataframe(audit_events, use_container_width=True, hide_index=True)
            else:
                st.info("No audit events recorded for this investigation.")


def render_qms_dashboard() -> None:
    st.subheader("Quality System Dashboard")
    stats = dashboard_stats()
    col_1, col_2, col_3, col_4, col_5 = st.columns(5)
    col_1.metric("Investigations", stats["total"])
    col_2.metric("OOS", stats["oos"])
    col_3.metric("OOT", stats["oot"])
    col_4.metric("E-signed", stats["signed"])
    col_5.metric("Open CAPA", stats["capa_open"])

    capa_actions = list_capa_actions()
    audit_events = list_audit_events(limit=50)
    col_a, col_b = st.columns([1.0, 1.1], gap="large")
    with col_a:
        st.markdown("**CAPA / Deviation Register**")
        if capa_actions:
            st.dataframe(capa_actions, use_container_width=True, hide_index=True)
        else:
            st.info("No CAPA actions created yet.")
    with col_b:
        st.markdown("**Recent Audit Events**")
        if audit_events:
            st.dataframe(audit_events, use_container_width=True, hide_index=True)
        else:
            st.info("No audit events recorded yet.")


def render_validation_pack() -> None:
    st.subheader("Validation Pack")
    st.write("These documents show how the project would be explained in a pharma software validation mindset.")

    docs = validation_pack()
    st.download_button(
        "Download Complete Validation Pack",
        data=combined_markdown_pack(docs),
        file_name="smart_oos_validation_pack.md",
        mime="text/markdown",
        type="primary",
    )

    for title, content in docs:
        with st.expander(title, expanded=title == "User Requirement Specification"):
            st.markdown(content)


def render_learning_map() -> None:
    st.subheader("Learning Map")
    st.markdown(learning_roadmap())

    st.subheader("Architecture")
    st.code(
        """
app.py
  Streamlit screens, forms, tabs, and buttons

src/oos_engine.py
  OOS/OOT rules, Phase 1 checklist, evidence review, risk score, report text

src/storage.py
  SQLite database, unique investigation IDs, saved history

src/report_export.py
  Markdown, DOCX, PDF, and printable HTML export helpers

src/validation_docs.py
  URS, test cases, validation summary, SOP guide, learning roadmap
        """.strip(),
        language="text",
    )

    with st.expander("URS"):
        st.markdown(user_requirement_specification())
    with st.expander("Validation test cases"):
        st.markdown(validation_test_cases())
    with st.expander("Validation summary"):
        st.markdown(validation_summary())
    with st.expander("SOP-style user guide"):
        st.markdown(sop_user_guide())


def inject_css() -> None:
    st.markdown(
        """
        <style>
          .stApp {
            background: #f6f8f7;
            color: #17211f;
          }
          .block-container {
            max-width: 1320px;
            padding-top: 1.4rem;
            padding-bottom: 3rem;
          }
          .app-header {
            background: #ffffff;
            border: 1px solid #d8e3df;
            border-left: 6px solid #0f766e;
            border-radius: 8px;
            padding: 20px 24px;
            margin-bottom: 18px;
            box-shadow: 0 12px 30px rgba(20, 36, 31, 0.05);
          }
          .app-header h1 {
            font-size: 2rem;
            line-height: 1.1;
            margin: 4px 0 6px;
            letter-spacing: 0;
          }
          .app-header p {
            margin: 0;
            color: #53645f;
            font-size: 1rem;
          }
          .eyebrow {
            color: #0f766e;
            text-transform: uppercase;
            font-weight: 700;
            font-size: 0.74rem;
            letter-spacing: 0;
          }
          .workflow-strip {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 10px;
            margin: 10px 0 18px;
          }
          .workflow-strip > div {
            background: #ffffff;
            border: 1px solid #d8e3df;
            border-radius: 8px;
            padding: 12px 13px;
            min-height: 88px;
          }
          .workflow-strip span {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 24px;
            height: 24px;
            border-radius: 50%;
            background: #e4f4f1;
            color: #0f766e;
            font-size: 0.78rem;
            font-weight: 800;
            margin-bottom: 7px;
          }
          .workflow-strip strong {
            display: block;
            font-size: 0.9rem;
            color: #16211f;
            line-height: 1.2;
          }
          .workflow-strip small {
            display: block;
            margin-top: 5px;
            color: #667772;
            line-height: 1.25;
          }
          .workflow-strip .active-role {
            background: #0f766e;
            border-color: #0f766e;
          }
          .workflow-strip .active-role strong,
          .workflow-strip .active-role small {
            color: #ffffff;
          }
          .signal-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 16px;
            margin: 16px 0 22px;
          }
          .signal-card {
            background: #ffffff;
            border: 1px solid #d8e3df;
            border-radius: 8px;
            padding: 16px 18px;
            min-height: 118px;
          }
          .signal-card strong {
            display: block;
            font-size: 1.22rem;
            line-height: 1.25;
            margin-top: 3px;
          }
          .signal-card p {
            margin: 8px 0 0;
            color: #586965;
          }
          .signal-label {
            color: #687a75;
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0;
          }
          .ok { color: #0f766e; }
          .warning { color: #b45309; }
          [data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid #d8e3df;
            border-radius: 8px;
            padding: 13px 14px;
          }
          div[data-testid="stExpander"] {
            background: #ffffff;
            border-radius: 8px;
            border-color: #d8e3df;
          }
          div[data-testid="stForm"], div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 8px;
          }
          .stButton > button, .stDownloadButton > button {
            border-radius: 7px;
            font-weight: 650;
          }
          @media (max-width: 800px) {
            .signal-grid {
              grid-template-columns: 1fr;
            }
            .workflow-strip {
              grid-template-columns: 1fr;
            }
            .app-header h1 {
              font-size: 1.55rem;
            }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
