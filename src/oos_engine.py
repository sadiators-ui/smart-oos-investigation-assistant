"""Rule engine for a training-oriented Phase 1 OOS investigation workflow."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from statistics import mean, pstdev
from typing import Dict, Iterable, List, Mapping, Optional, Sequence


ANSWER_LABELS = {
    "acceptable": "Acceptable / verified",
    "issue": "Issue found",
    "not_checked": "Not checked yet",
    "not_applicable": "Not applicable",
}

EVIDENCE_LABELS = {
    "available": "Available / reviewed",
    "missing": "Missing / not reviewed",
    "not_applicable": "Not applicable",
}


@dataclass(frozen=True)
class TestResult:
    product_name: str
    batch_no: str
    test_name: str
    method_id: str
    analyst: str
    instrument: str
    observed_result: float
    lower_limit: float
    upper_limit: float
    unit: str = "%"


@dataclass(frozen=True)
class ResultAssessment:
    status_code: str
    status_label: str
    direction: str
    summary: str
    is_oos: bool
    margin: float


@dataclass(frozen=True)
class TrendAssessment:
    status_code: str
    status_label: str
    summary: str
    is_oot: bool
    historical_mean: Optional[float]
    difference_from_mean: Optional[float]
    z_score: Optional[float]
    historical_count: int


@dataclass(frozen=True)
class InvestigationItem:
    id: str
    category: str
    question: str
    why_it_matters: str
    issue_label: str
    root_cause: str
    recommendation: str
    severity: str


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    category: str
    label: str
    why_it_matters: str


@dataclass(frozen=True)
class InvestigationAnalysis:
    risk_level: str
    probable_root_cause: str
    retest_decision: str
    phase1_conclusion: str
    next_actions: List[str]
    issue_items: List[InvestigationItem]
    gap_items: List[InvestigationItem]
    acceptable_items: List[InvestigationItem]
    risk_score: int = 0
    risk_band: str = "Low"
    evidence_gap_count: int = 0
    evidence_complete_count: int = 0
    trend_assessment: Optional[TrendAssessment] = None


CORE_CHECKLIST: List[InvestigationItem] = [
    InvestigationItem(
        id="sample_weight",
        category="Sample preparation",
        question="Was the sample weight correct and traceable to the worksheet?",
        why_it_matters="A wrong sample weight directly shifts assay, impurity, and content results.",
        issue_label="Sample weight mismatch or missing traceability",
        root_cause="Incorrect or unverified sample weight during sample preparation.",
        recommendation="Review balance printouts, worksheet entries, and preparation records before any repeat testing.",
        severity="major",
    ),
    InvestigationItem(
        id="dilution_factor",
        category="Sample preparation",
        question="Was the dilution factor calculated and entered correctly?",
        why_it_matters="Dilution mistakes can make a good sample look artificially low or high.",
        issue_label="Dilution factor error",
        root_cause="Incorrect dilution factor or volumetric preparation error.",
        recommendation="Recalculate all dilutions independently and compare against the approved method.",
        severity="critical",
    ),
    InvestigationItem(
        id="standard_potency",
        category="Reference standard",
        question="Was reference standard potency entered correctly?",
        why_it_matters="Assay calculations depend on the assigned potency of the reference standard.",
        issue_label="Incorrect potency or standard factor",
        root_cause="Reference standard potency, water content, or correction factor was entered incorrectly.",
        recommendation="Verify the standard certificate, potency correction, and calculation sheet.",
        severity="critical",
    ),
    InvestigationItem(
        id="system_suitability",
        category="Instrument and method",
        question="Was system suitability acceptable before sample analysis?",
        why_it_matters="System suitability proves the method and instrument were performing well enough to trust results.",
        issue_label="System suitability failure or missing evidence",
        root_cause="Analytical system was not demonstrated to be suitable before reporting the result.",
        recommendation="Review chromatographic suitability parameters before considering the result valid.",
        severity="critical",
    ),
    InvestigationItem(
        id="rsd",
        category="Instrument and method",
        question="Was %RSD within the approved method limit?",
        why_it_matters="High %RSD suggests poor repeatability, unstable response, or technique problems.",
        issue_label="High %RSD",
        root_cause="Poor precision in standard or sample replicate results.",
        recommendation="Check replicate injections, standard preparation, autosampler performance, and method precision criteria.",
        severity="major",
    ),
    InvestigationItem(
        id="instrument_calibration",
        category="Instrument and method",
        question="Was the instrument calibration or qualification valid on the analysis date?",
        why_it_matters="Expired calibration weakens confidence that the instrument result is reliable.",
        issue_label="Calibration or qualification not valid",
        root_cause="Instrument calibration, qualification, or maintenance status was not valid for use.",
        recommendation="Confirm calibration status, maintenance logs, and instrument suitability before reporting.",
        severity="critical",
    ),
    InvestigationItem(
        id="calculation_verification",
        category="Data review",
        question="Were formulas, spreadsheet cells, and manual calculations independently verified?",
        why_it_matters="Calculation errors are common assignable lab errors and are often correctable with documented evidence.",
        issue_label="Calculation or transcription error",
        root_cause="Formula, transcription, or calculation error in the reported result.",
        recommendation="Perform independent calculation verification and document the corrected value with QA oversight.",
        severity="critical",
    ),
    InvestigationItem(
        id="integration_review",
        category="Data review",
        question="Were chromatograms, peak integration, and processing methods reviewed?",
        why_it_matters="Incorrect peak integration can change reported assay or impurity values.",
        issue_label="Questionable integration or processing",
        root_cause="Incorrect chromatographic integration or data processing method.",
        recommendation="Review raw data, integration events, audit trail, and approved processing method.",
        severity="major",
    ),
    InvestigationItem(
        id="reagent_expiry",
        category="Materials",
        question="Were standards, reagents, solvents, and mobile phases within expiry?",
        why_it_matters="Expired or degraded materials can affect response, recovery, and chromatographic behavior.",
        issue_label="Expired or unsuitable laboratory material",
        root_cause="Expired, degraded, or unsuitable standard, reagent, solvent, or mobile phase used in analysis.",
        recommendation="Check preparation logs, expiry dates, storage conditions, and reagent labels.",
        severity="major",
    ),
    InvestigationItem(
        id="sample_storage",
        category="Materials",
        question="Was the sample stored and handled according to the method or specification?",
        why_it_matters="Improper storage can cause degradation, moisture change, or contamination.",
        issue_label="Sample storage or handling concern",
        root_cause="Sample handling, storage, or chain-of-custody concern before or during analysis.",
        recommendation="Review sample receipt, storage conditions, hold time, and chain-of-custody records.",
        severity="major",
    ),
    InvestigationItem(
        id="method_parameters",
        category="Method execution",
        question="Were approved method parameters followed without unauthorized changes?",
        why_it_matters="Small method changes can alter recovery, response, or separation quality.",
        issue_label="Method parameter deviation",
        root_cause="Approved method parameters were not followed during execution.",
        recommendation="Compare actual run conditions against method requirements and document any deviation.",
        severity="major",
    ),
    InvestigationItem(
        id="analyst_technique",
        category="Analyst technique",
        question="Was analyst technique acceptable with no documented handling concern?",
        why_it_matters="Technique issues such as pipetting, mixing, filtration, or transfer losses can bias results.",
        issue_label="Analyst technique concern",
        root_cause="Possible analyst technique or handling error during preparation or analysis.",
        recommendation="Review analyst notes, preparation sequence, training status, and supervisor observations.",
        severity="major",
    ),
]


TEST_SPECIFIC_CHECKLISTS: Dict[str, List[InvestigationItem]] = {
    "Assay": [
        InvestigationItem(
            id="assay_standard_solution_stability",
            category="Assay-specific checks",
            question="Was standard and sample solution stability acceptable for the run time?",
            why_it_matters="Unstable solutions can create a false low assay or changing response across a sequence.",
            issue_label="Solution stability concern",
            root_cause="Standard or sample solution may not have remained stable during the analytical run.",
            recommendation="Compare preparation time, injection time, and method-defined solution stability window.",
            severity="major",
        ),
        InvestigationItem(
            id="assay_peak_purity",
            category="Assay-specific checks",
            question="Was the main analyte peak free from interference or co-elution?",
            why_it_matters="Co-elution can bias assay quantitation and hide degradation or matrix effects.",
            issue_label="Potential assay peak interference",
            root_cause="Assay peak purity or chromatographic separation concern.",
            recommendation="Review peak purity, resolution, blank/placebo interference, and chromatographic separation.",
            severity="major",
        ),
    ],
    "Dissolution": [
        InvestigationItem(
            id="dissolution_medium_volume",
            category="Dissolution-specific checks",
            question="Was dissolution medium volume correct in each vessel?",
            why_it_matters="Incorrect volume changes concentration and can produce false low or high dissolution values.",
            issue_label="Dissolution medium volume error",
            root_cause="Incorrect dissolution medium volume in one or more vessels.",
            recommendation="Review vessel preparation records and volume verification.",
            severity="critical",
        ),
        InvestigationItem(
            id="dissolution_temperature",
            category="Dissolution-specific checks",
            question="Was bath temperature maintained within the method range?",
            why_it_matters="Temperature directly affects dissolution rate and repeatability.",
            issue_label="Dissolution temperature excursion",
            root_cause="Dissolution bath temperature was outside the approved method range.",
            recommendation="Review bath temperature logs and instrument qualification records.",
            severity="major",
        ),
        InvestigationItem(
            id="dissolution_rpm",
            category="Dissolution-specific checks",
            question="Was paddle or basket speed set correctly?",
            why_it_matters="Wrong RPM can slow or speed drug release and cause misleading results.",
            issue_label="Dissolution rotation speed error",
            root_cause="Paddle or basket speed did not match the approved method.",
            recommendation="Review method settings, instrument printout, and analyst setup record.",
            severity="critical",
        ),
        InvestigationItem(
            id="dissolution_sampling",
            category="Dissolution-specific checks",
            question="Was sampling time, position, filtration, and replacement volume handled correctly?",
            why_it_matters="Sampling errors can distort individual vessel results and stage conclusions.",
            issue_label="Dissolution sampling error",
            root_cause="Sampling time, position, filtration, or replacement volume was not controlled.",
            recommendation="Review sampling log, time stamps, filter suitability, and vessel replacement records.",
            severity="major",
        ),
    ],
    "Related Substances": [
        InvestigationItem(
            id="rs_sample_degradation",
            category="Impurity-specific checks",
            question="Was sample degradation during preparation or storage ruled out?",
            why_it_matters="Degradation during lab handling can create false high impurity results.",
            issue_label="Sample degradation during lab handling",
            root_cause="Sample degraded during preparation, storage, or analysis hold time.",
            recommendation="Review solution stability, diluent suitability, storage condition, and sequence duration.",
            severity="critical",
        ),
        InvestigationItem(
            id="rs_blank_interference",
            category="Impurity-specific checks",
            question="Were blank, diluent, placebo, and carryover interference reviewed?",
            why_it_matters="Small interference peaks can be mistaken for reportable impurities.",
            issue_label="Blank, placebo, or carryover interference",
            root_cause="Interference or carryover may have inflated impurity results.",
            recommendation="Review blanks, placebo, carryover checks, and integration around impurity retention times.",
            severity="major",
        ),
        InvestigationItem(
            id="rs_impurity_standard",
            category="Impurity-specific checks",
            question="Were impurity standards, relative response factors, and reporting thresholds correct?",
            why_it_matters="Wrong impurity factors or thresholds can change pass/fail decisions.",
            issue_label="Impurity standard or RRF error",
            root_cause="Impurity standard, relative response factor, or reporting threshold was entered incorrectly.",
            recommendation="Verify impurity standard COA, RRF table, and method reporting limits.",
            severity="critical",
        ),
    ],
    "Content Uniformity": [
        InvestigationItem(
            id="cu_unit_identity",
            category="Content uniformity-specific checks",
            question="Were individual unit identities and weights preserved correctly?",
            why_it_matters="Mixing up unit identities can invalidate individual-unit conclusions.",
            issue_label="Individual unit identity or weight mix-up",
            root_cause="Individual unit identity, weight, or result mapping may be incorrect.",
            recommendation="Review unit numbering, weighing records, worksheet transfer, and result mapping.",
            severity="critical",
        ),
        InvestigationItem(
            id="cu_acceptance_value",
            category="Content uniformity-specific checks",
            question="Was the acceptance value calculation verified?",
            why_it_matters="Content uniformity decisions rely on correct average, standard deviation, and acceptance value.",
            issue_label="Acceptance value calculation issue",
            root_cause="Content uniformity acceptance value or individual result calculation was incorrect.",
            recommendation="Independently verify average, standard deviation, AV formula, and individual limits.",
            severity="critical",
        ),
    ],
    "Water Content": [
        InvestigationItem(
            id="water_kf_standardization",
            category="Water content-specific checks",
            question="Was Karl Fischer standardization or titer valid?",
            why_it_matters="An incorrect titer directly biases reported water content.",
            issue_label="KF titer or standardization issue",
            root_cause="Karl Fischer titer, standardization, or reagent factor was not valid.",
            recommendation="Verify titer determination, reagent lot, expiry, and instrument suitability.",
            severity="critical",
        ),
        InvestigationItem(
            id="water_sample_exposure",
            category="Water content-specific checks",
            question="Was sample exposure to ambient humidity controlled?",
            why_it_matters="Hygroscopic samples can gain or lose moisture quickly during handling.",
            issue_label="Humidity exposure concern",
            root_cause="Sample may have been exposed to uncontrolled humidity during handling.",
            recommendation="Review sample handling time, container closure, humidity controls, and analyst notes.",
            severity="major",
        ),
    ],
}

# Backward-compatible name used by tests and older app code.
CHECKLIST = CORE_CHECKLIST


EVIDENCE_ITEMS: List[EvidenceItem] = [
    EvidenceItem(
        id="worksheet",
        category="Worksheet",
        label="Analytical worksheet / calculation sheet",
        why_it_matters="Shows the raw preparation values and calculation trail.",
    ),
    EvidenceItem(
        id="raw_data",
        category="Raw data",
        label="Chromatograms, spectra, dissolution printouts, or raw instrument data",
        why_it_matters="Supports whether the reported result matches the original data.",
    ),
    EvidenceItem(
        id="audit_trail",
        category="Data integrity",
        label="Audit trail or processing history",
        why_it_matters="Shows edits, reintegration, reprocessing, or unusual data activity.",
    ),
    EvidenceItem(
        id="calibration",
        category="Instrument",
        label="Calibration / qualification status",
        why_it_matters="Confirms the instrument was valid for GMP use.",
    ),
    EvidenceItem(
        id="standard_coa",
        category="Reference standard",
        label="Reference standard COA and potency correction",
        why_it_matters="Supports the standard factor used in calculations.",
    ),
    EvidenceItem(
        id="reagent_log",
        category="Materials",
        label="Reagent, solvent, mobile phase, or medium preparation log",
        why_it_matters="Confirms materials were suitable, prepared correctly, and within expiry.",
    ),
    EvidenceItem(
        id="analyst_training",
        category="Training",
        label="Analyst training and method qualification record",
        why_it_matters="Supports analyst qualification for the performed method.",
    ),
    EvidenceItem(
        id="supervisor_review",
        category="Review",
        label="Supervisor or second-person review evidence",
        why_it_matters="Supports GMP review before QA decision-making.",
    ),
]


def classify_result(observed_result: float, lower_limit: float, upper_limit: float, unit: str = "%") -> ResultAssessment:
    """Compare a result against its specification limits."""
    if lower_limit > upper_limit:
        raise ValueError("Lower specification limit cannot be greater than upper specification limit.")

    if observed_result < lower_limit:
        margin = lower_limit - observed_result
        return ResultAssessment(
            status_code="OOS_LOW",
            status_label="OOS - Low result",
            direction="low",
            summary=(
                f"Observed result is {margin:.3g}{unit} below the lower specification limit "
                f"({observed_result:.3g}{unit} vs {lower_limit:.3g}{unit})."
            ),
            is_oos=True,
            margin=margin,
        )

    if observed_result > upper_limit:
        margin = observed_result - upper_limit
        return ResultAssessment(
            status_code="OOS_HIGH",
            status_label="OOS - High result",
            direction="high",
            summary=(
                f"Observed result is {margin:.3g}{unit} above the upper specification limit "
                f"({observed_result:.3g}{unit} vs {upper_limit:.3g}{unit})."
            ),
            is_oos=True,
            margin=margin,
        )

    closest_margin = min(observed_result - lower_limit, upper_limit - observed_result)
    return ResultAssessment(
        status_code="PASS",
        status_label="Within specification",
        direction="within",
        summary=(
            f"Observed result is within specification "
            f"({lower_limit:.3g}{unit} to {upper_limit:.3g}{unit})."
        ),
        is_oos=False,
        margin=closest_margin,
    )


def analyze_trend(
    observed_result: float,
    historical_results: Sequence[float],
    lower_limit: float,
    upper_limit: float,
    unit: str = "%",
    absolute_threshold: float = 1.5,
    z_threshold: float = 2.0,
) -> TrendAssessment:
    """Flag possible OOT behavior for in-specification results."""
    clean_history = [value for value in historical_results if lower_limit <= value <= upper_limit]

    if observed_result < lower_limit or observed_result > upper_limit:
        return TrendAssessment(
            status_code="OOS_PRIORITY",
            status_label="OOS takes priority",
            summary="Trend review is secondary because the current result is already out of specification.",
            is_oot=False,
            historical_mean=None,
            difference_from_mean=None,
            z_score=None,
            historical_count=len(clean_history),
        )

    if len(clean_history) < 3:
        return TrendAssessment(
            status_code="INSUFFICIENT_HISTORY",
            status_label="Trend not assessed",
            summary="At least three previous in-specification batch results are needed for basic OOT screening.",
            is_oot=False,
            historical_mean=None,
            difference_from_mean=None,
            z_score=None,
            historical_count=len(clean_history),
        )

    historical_mean = mean(clean_history)
    standard_deviation = pstdev(clean_history)
    difference = observed_result - historical_mean
    z_score = abs(difference) / standard_deviation if standard_deviation > 0 else 0.0
    is_oot = abs(difference) >= absolute_threshold or z_score >= z_threshold

    if is_oot:
        return TrendAssessment(
            status_code="POSSIBLE_OOT",
            status_label="Possible OOT",
            summary=(
                f"Current result is within specification but differs from the historical mean by "
                f"{difference:.3g}{unit} (mean {historical_mean:.3g}{unit}, z-score {z_score:.2f})."
            ),
            is_oot=True,
            historical_mean=historical_mean,
            difference_from_mean=difference,
            z_score=z_score,
            historical_count=len(clean_history),
        )

    return TrendAssessment(
        status_code="WITHIN_TREND",
        status_label="Within trend",
        summary=(
            f"Current result is consistent with the previous batch trend "
            f"(mean {historical_mean:.3g}{unit}, z-score {z_score:.2f})."
        ),
        is_oot=False,
        historical_mean=historical_mean,
        difference_from_mean=difference,
        z_score=z_score,
        historical_count=len(clean_history),
    )


def get_item(item_id: str, checklist: Optional[Sequence[InvestigationItem]] = None) -> InvestigationItem:
    for item in checklist or all_checklist_items():
        if item.id == item_id:
            return item
    raise KeyError(f"Unknown investigation item: {item_id}")


def all_checklist_items() -> List[InvestigationItem]:
    items = list(CORE_CHECKLIST)
    for test_items in TEST_SPECIFIC_CHECKLISTS.values():
        items.extend(test_items)
    return items


def get_checklist_for_test(test_name: str) -> List[InvestigationItem]:
    return list(CORE_CHECKLIST) + list(TEST_SPECIFIC_CHECKLISTS.get(test_name, []))


def grouped_checklist(
    test_name: Optional[str] = None,
    checklist: Optional[Sequence[InvestigationItem]] = None,
) -> Dict[str, List[InvestigationItem]]:
    selected_items = list(checklist or (get_checklist_for_test(test_name) if test_name else CORE_CHECKLIST))
    groups: Dict[str, List[InvestigationItem]] = {}
    for item in selected_items:
        groups.setdefault(item.category, []).append(item)
    return groups


def analyze_investigation(
    assessment: ResultAssessment,
    responses: Mapping[str, str],
    evidence_responses: Optional[Mapping[str, str]] = None,
    checklist: Optional[Sequence[InvestigationItem]] = None,
    trend_assessment: Optional[TrendAssessment] = None,
) -> InvestigationAnalysis:
    """Turn checklist answers, evidence status, and trend review into a Phase 1 conclusion."""
    selected_checklist = list(checklist or CORE_CHECKLIST)
    evidence_responses = evidence_responses or {}
    issue_items = _items_with_answer(responses, "issue", selected_checklist)
    gap_items = _items_with_answer(responses, "not_checked", selected_checklist)
    acceptable_items = _items_with_answer(responses, "acceptable", selected_checklist)
    evidence_gap_count = sum(1 for value in evidence_responses.values() if value == "missing")
    evidence_complete_count = sum(1 for value in evidence_responses.values() if value == "available")
    risk_score = calculate_risk_score(
        assessment=assessment,
        issue_items=issue_items,
        gap_items=gap_items,
        evidence_gap_count=evidence_gap_count,
        trend_assessment=trend_assessment,
    )
    risk_band = risk_band_from_score(risk_score)

    if not assessment.is_oos and trend_assessment and trend_assessment.is_oot:
        return InvestigationAnalysis(
            risk_level="Possible OOT signal",
            probable_root_cause="No OOS was detected, but the result is unusual versus previous batch history.",
            retest_decision="OOS retesting is not indicated. Trend review and QA notification may be appropriate.",
            phase1_conclusion=(
                "The result is within specification but may be out of trend. Review previous batches, method history, "
                "manufacturing context, and any recent laboratory or process changes."
            ),
            next_actions=[
                "Document the trend signal and compare against site OOT procedure.",
                "Review previous batch data, control charts, and any process changes.",
                "Escalate to QA if the trend is confirmed or recurring.",
            ],
            issue_items=issue_items,
            gap_items=gap_items,
            acceptable_items=acceptable_items,
            risk_score=risk_score,
            risk_band=risk_band,
            evidence_gap_count=evidence_gap_count,
            evidence_complete_count=evidence_complete_count,
            trend_assessment=trend_assessment,
        )

    if not assessment.is_oos:
        return InvestigationAnalysis(
            risk_level="No OOS detected",
            probable_root_cause="Not applicable because the result is within specification.",
            retest_decision="Retesting is not indicated by this result assessment.",
            phase1_conclusion="No Phase 1 OOS investigation is required for an in-specification result.",
            next_actions=["Complete routine QC review and release workflow if all other tests are acceptable."],
            issue_items=issue_items,
            gap_items=gap_items,
            acceptable_items=acceptable_items,
            risk_score=risk_score,
            risk_band=risk_band,
            evidence_gap_count=evidence_gap_count,
            evidence_complete_count=evidence_complete_count,
            trend_assessment=trend_assessment,
        )

    if issue_items:
        root_causes = _join_sentences(item.root_cause for item in issue_items)
        return InvestigationAnalysis(
            risk_level="Assignable laboratory error suspected",
            probable_root_cause=root_causes,
            retest_decision=(
                "Retesting may be scientifically justified after QA approval because Phase 1 identified "
                "one or more potential assignable laboratory errors."
            ),
            phase1_conclusion=(
                "The OOS result should not be invalidated automatically. The identified issue must be supported "
                "with objective evidence, documented, reviewed by QA, and assessed for impact."
            ),
            next_actions=[
                "Attach objective evidence for each issue found.",
                "Open deviation or laboratory investigation record according to site procedure.",
                "Obtain QA approval before any repeat preparation, reinjection, or retest.",
                "Assess whether the same error could affect other batches, samples, or results.",
            ],
            issue_items=issue_items,
            gap_items=gap_items,
            acceptable_items=acceptable_items,
            risk_score=risk_score,
            risk_band=risk_band,
            evidence_gap_count=evidence_gap_count,
            evidence_complete_count=evidence_complete_count,
            trend_assessment=trend_assessment,
        )

    if gap_items or evidence_gap_count:
        return InvestigationAnalysis(
            risk_level="Investigation incomplete",
            probable_root_cause="No assignable laboratory error has been confirmed yet.",
            retest_decision=(
                "Retesting is not justified yet because Phase 1 still has unresolved checklist or evidence gaps."
            ),
            phase1_conclusion=(
                "Continue the laboratory investigation until open checks are completed or formally justified "
                "as not applicable."
            ),
            next_actions=[
                "Complete all unresolved Phase 1 checks.",
                "Document why any item is not applicable.",
                "Escalate to QA if records are missing or cannot be verified.",
            ],
            issue_items=issue_items,
            gap_items=gap_items,
            acceptable_items=acceptable_items,
            risk_score=risk_score,
            risk_band=risk_band,
            evidence_gap_count=evidence_gap_count,
            evidence_complete_count=evidence_complete_count,
            trend_assessment=trend_assessment,
        )

    return InvestigationAnalysis(
        risk_level="No assignable lab error found in Phase 1",
        probable_root_cause="No confirmed laboratory root cause was identified during Phase 1 review.",
        retest_decision=(
            "Routine retesting is not justified solely to obtain a passing result. Escalate according to the "
            "site OOS procedure."
        ),
        phase1_conclusion=(
            "Phase 1 did not identify an assignable laboratory error. The OOS result remains valid for escalation "
            "to QA and potential Phase 2 manufacturing or full-scale investigation."
        ),
        next_actions=[
            "Notify QA and laboratory management.",
            "Preserve raw data, worksheets, chromatograms, audit trails, and sample records.",
            "Initiate Phase 2 or expanded investigation according to procedure.",
        ],
        issue_items=issue_items,
        gap_items=gap_items,
        acceptable_items=acceptable_items,
        risk_score=risk_score,
        risk_band=risk_band,
        evidence_gap_count=evidence_gap_count,
        evidence_complete_count=evidence_complete_count,
        trend_assessment=trend_assessment,
    )


def calculate_risk_score(
    assessment: ResultAssessment,
    issue_items: Sequence[InvestigationItem],
    gap_items: Sequence[InvestigationItem],
    evidence_gap_count: int,
    trend_assessment: Optional[TrendAssessment] = None,
) -> int:
    score = 20 if assessment.is_oos else 0
    if trend_assessment and trend_assessment.is_oot:
        score += 18
    for item in issue_items:
        score += {"critical": 32, "major": 20, "minor": 10}.get(item.severity, 12)
    score += len(gap_items) * 6
    score += evidence_gap_count * 5
    return min(score, 100)


def risk_band_from_score(score: int) -> str:
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 25:
        return "Medium"
    return "Low"


def generate_report(
    test_result: TestResult,
    assessment: ResultAssessment,
    responses: Mapping[str, str],
    analysis: InvestigationAnalysis,
    observations: str = "",
    immediate_actions: str = "",
    investigation_date: Optional[date] = None,
    investigation_id: str = "Draft",
    record_status: str = "Draft",
    prepared_by: str = "",
    qa_reviewer: str = "",
    qa_decision: str = "Pending QA review",
    evidence_responses: Optional[Mapping[str, str]] = None,
    checklist: Optional[Sequence[InvestigationItem]] = None,
    trend_assessment: Optional[TrendAssessment] = None,
) -> str:
    """Generate a structured Markdown investigation report."""
    investigation_date = investigation_date or date.today()
    observations = observations.strip() or "No additional analyst observations entered."
    immediate_actions = immediate_actions.strip() or "No immediate containment action entered."
    prepared_by = prepared_by.strip() or test_result.analyst or "Not entered"
    qa_reviewer = qa_reviewer.strip() or "Pending"
    evidence_responses = evidence_responses or {}
    selected_checklist = list(checklist or CORE_CHECKLIST)
    trend_assessment = trend_assessment or analysis.trend_assessment

    lines = [
        "# Phase 1 OOS Investigation Report",
        "",
        "## Administrative Details",
        f"- Investigation ID: {investigation_id}",
        f"- Investigation date: {investigation_date.isoformat()}",
        f"- Record status: {record_status}",
        f"- Prepared by: {prepared_by}",
        f"- QA reviewer: {qa_reviewer}",
        f"- QA decision: {qa_decision}",
        f"- Product: {test_result.product_name or 'Not entered'}",
        f"- Batch number: {test_result.batch_no or 'Not entered'}",
        f"- Test: {test_result.test_name or 'Not entered'}",
        f"- Method ID: {test_result.method_id or 'Not entered'}",
        f"- Analyst: {test_result.analyst or 'Not entered'}",
        f"- Instrument: {test_result.instrument or 'Not entered'}",
        "",
        "## Result Assessment",
        f"- Specification: {test_result.lower_limit:.3g}{test_result.unit} to {test_result.upper_limit:.3g}{test_result.unit}",
        f"- Observed result: {test_result.observed_result:.3g}{test_result.unit}",
        f"- Status: {assessment.status_label}",
        f"- Assessment summary: {assessment.summary}",
        f"- Risk score: {analysis.risk_score}/100",
        f"- Risk band: {analysis.risk_band}",
        "",
        "## Trend / OOT Review",
        _format_trend_line(trend_assessment),
        "",
        "## Phase 1 Checklist Findings",
    ]

    for item in selected_checklist:
        answer = responses.get(item.id, "not_checked")
        answer_label = ANSWER_LABELS.get(answer, answer)
        lines.append(f"- {item.category} - {item.question} **{answer_label}.**")

    lines.extend(["", "## Evidence Review"])
    for item in EVIDENCE_ITEMS:
        evidence_label = EVIDENCE_LABELS.get(evidence_responses.get(item.id, "missing"), "Missing / not reviewed")
        lines.append(f"- {item.category} - {item.label}: **{evidence_label}.**")

    lines.extend(
        [
            "",
            "## Issues Identified",
            *_format_issue_lines(analysis.issue_items),
            "",
            "## Open Review Gaps",
            *_format_gap_lines(analysis.gap_items, analysis.evidence_gap_count),
            "",
            "## Analyst Observations",
            observations,
            "",
            "## Immediate Actions / Containment",
            immediate_actions,
            "",
            "## Root Cause Evaluation",
            f"- Risk level: {analysis.risk_level}",
            f"- Probable root cause: {analysis.probable_root_cause}",
            f"- Retest position: {analysis.retest_decision}",
            "",
            "## Phase 1 Conclusion",
            analysis.phase1_conclusion,
            "",
            "## Recommended Next Actions",
            *[f"- {action}" for action in analysis.next_actions],
            "",
            "## GMP Note",
            (
                "This draft is a training aid. Real OOS conclusions require approved site procedures, "
                "objective evidence, supervisory review, and QA approval."
            ),
        ]
    )

    return "\n".join(lines)


def parse_historical_results(raw_values: str) -> List[float]:
    values: List[float] = []
    for chunk in raw_values.replace("\n", ",").split(","):
        value = chunk.strip()
        if not value:
            continue
        values.append(float(value))
    return values


def _items_with_answer(
    responses: Mapping[str, str],
    answer: str,
    checklist: Sequence[InvestigationItem],
) -> List[InvestigationItem]:
    return [item for item in checklist if responses.get(item.id) == answer]


def _join_sentences(sentences: Iterable[str]) -> str:
    cleaned = [sentence.strip().rstrip(".") for sentence in sentences if sentence.strip()]
    if not cleaned:
        return "No confirmed root cause identified."
    if len(cleaned) == 1:
        return f"{cleaned[0]}."
    return "; ".join(cleaned) + "."


def _format_issue_lines(items: Sequence[InvestigationItem]) -> List[str]:
    if not items:
        return ["No checklist issues were marked as confirmed."]
    return [
        f"- {item.issue_label}: {item.root_cause} Recommended check: {item.recommendation}"
        for item in items
    ]


def _format_gap_lines(items: Sequence[InvestigationItem], evidence_gap_count: int = 0) -> List[str]:
    lines: List[str] = []
    if items:
        lines.extend(f"- {item.question}" for item in items)
    if evidence_gap_count:
        lines.append(f"- {evidence_gap_count} evidence item(s) are missing or not reviewed.")
    if not lines:
        return ["No unresolved Phase 1 review gaps were marked."]
    return lines


def _format_trend_line(trend_assessment: Optional[TrendAssessment]) -> str:
    if not trend_assessment:
        return "- Trend review was not performed."
    return f"- {trend_assessment.status_label}: {trend_assessment.summary}"

