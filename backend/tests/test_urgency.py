from pathlib import Path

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
