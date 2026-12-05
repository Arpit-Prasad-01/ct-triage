"""ASPECTS placeholder: no region-labelled model is available in P2."""
from __future__ import annotations

from ..schemas import AspectsEstimate


def estimate_aspects(_volume) -> AspectsEstimate:
    return AspectsEstimate(score=None, label="estimate - not validated")
