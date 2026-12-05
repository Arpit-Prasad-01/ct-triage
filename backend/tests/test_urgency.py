from pathlib import Path

import pytest

from app.schemas import Finding, FindingDetails, Metrics
from app.pipeline.urgency import evaluate_urgency


POLICY = Path(__file__).resolve().parents[2] / "shared" / "urgency_policy.yaml"


def finding(identifier, positive):
    return Finding(
        id=identifier, name_en=identifier, name_hi=identifier, modality="CT", compartment="parenchyma",
        probability=1.0 if positive else 0.0, positive=positive, status="screening", details=FindingDetails(),
    )


def test_critical_rule_wins_for_bleed_and_shift():
    result = evaluate_urgency([finding("ct_ich_any", True), finding("ct_midline_shift", True)], Metrics(), POLICY)
    assert result.level == "CRITICAL"


def test_urgent_bleed_without_critical_condition():
    result = evaluate_urgency([finding("ct_ich_any", True)], Metrics(), POLICY)
    assert result.level == "URGENT"


def test_normal_is_not_clearance():
    result = evaluate_urgency([finding("ct_ich_any", False)], Metrics(), POLICY)
    assert result.level == "NORMAL"
    assert "not a clearance" in result.label_en


@pytest.mark.parametrize("multidisease_id", ["ct_infarct", "ct_fracture", "ct_hydrocephalus"])
def test_unverified_multidisease_positive_is_review(multidisease_id):
    findings = [finding(multidisease_id, True), finding("ct_ich_any", False)]
    result = evaluate_urgency(
        findings,
        Metrics(),
        POLICY,
        ["ct_multidisease: DICOM window is not verified"],
    )
    assert result.level == "REVIEW"


def test_ich_positive_stays_urgent_with_unverified_multidisease_warning():
    findings = [finding("ct_infarct", True), finding("ct_ich_any", True)]
    result = evaluate_urgency(
        findings,
        Metrics(),
        POLICY,
        ["ct_multidisease: DICOM window is not verified"],
    )
    assert result.level == "URGENT"


def test_no_positive_finding_is_normal_with_unverified_warning():
    findings = [finding("ct_infarct", False), finding("ct_ich_any", False)]
    result = evaluate_urgency(
        findings,
        Metrics(),
        POLICY,
        ["ct_multidisease: DICOM window is not verified"],
    )
    assert result.level == "NORMAL"
