"""Deterministic numeric metrics; no language generation belongs here."""
from __future__ import annotations

import numpy as np


def mask_metrics(mask: np.ndarray | None, spacing_mm, findings) -> dict:
    positive = [finding for finding in findings if finding.positive]
    subtype_probabilities = {
        finding.details.class_ or finding.id: float(finding.probability)
        for finding in findings
        if finding.id.startswith("ct_ich_") and finding.id != "ct_ich_any"
    }
    result = {
        "hemorrhage_detected": any(finding.id == "ct_ich_any" and finding.positive for finding in findings),
        "subtypes": [finding.name_en for finding in positive if finding.id.startswith("ct_ich_") and finding.id != "ct_ich_any"],
        "subtype_probabilities": subtype_probabilities,
        "estimated_volume_cm3": None,
        "slice_range": None,
    }
    if mask is None or spacing_mm is None or any(value is None for value in spacing_mm):
        return result
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 3 or not mask.any():
        return result
    dz, dy, dx = (float(value) for value in spacing_mm)
    result["estimated_volume_cm3"] = float(mask.sum() * dz * dy * dx / 1000.0)
    slices = np.where(mask.any(axis=(1, 2)))[0]
    result["slice_range"] = [int(slices[0]), int(slices[-1])]
    return result
