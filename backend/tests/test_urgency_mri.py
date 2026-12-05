from pathlib import Path

import pytest

from app.pipeline.urgency import evaluate_urgency
from app.schemas import Finding

POLICY = Path(__file__).resolve().parents[2] / "shared" / "urgency_policy.yaml"


def level(*ids: str) -> str:
    findings = [Finding.model_construct(id=item, positive=True) for item in ids]
    return evaluate_urgency(findings, {}, POLICY).level


@pytest.mark.parametrize("name", ["glioma", "meningioma", "pituitary"])
def test_mri_tumour_flag_asks_for_review(name):
    assert level(f"mri_tumor_{name}") == "REVIEW"


def test_mri_no_tumour_stays_normal():
    assert level("mri_tumor_no_tumor") == "NORMAL"


def test_mri_tumour_flag_wins_over_no_tumour():
    assert level("mri_tumor_glioma", "mri_tumor_no_tumor") == "REVIEW"
