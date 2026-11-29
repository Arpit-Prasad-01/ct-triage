"""Simple, non-validated midline estimate used only as a review flag."""
from __future__ import annotations

import numpy as np


def estimate_midline_shift(array: np.ndarray, spacing_mm, threshold_mm: float = 5.0) -> dict:
    if array is None or np.asarray(array).ndim != 3 or spacing_mm is None or spacing_mm[2] is None:
        return {"flag": None, "mm": None, "label": "heuristic estimate - unavailable"}
    volume = np.asarray(array, dtype=np.float32)
    if not np.isfinite(volume).all() or float(np.ptp(volume)) <= 1e-6:
        return {"flag": None, "mm": None, "label": "heuristic estimate - unreliable"}
    positive = volume > np.percentile(volume, 90)
    if int(positive.sum()) < 10:
        return {"flag": None, "mm": None, "label": "heuristic estimate - unreliable"}
    y_indices, x_indices = np.where(positive.any(axis=0))
    if len(x_indices) < 2:
        return {"flag": None, "mm": None, "label": "heuristic estimate - unreliable"}
    center_x = (volume.shape[2] - 1) / 2.0
    weights = np.maximum(volume - np.percentile(volume, 50), 0)
    coords = np.indices(volume.shape)
    weight_sum = float(weights.sum())
    if weight_sum <= 1e-6:
        return {"flag": None, "mm": None, "label": "heuristic estimate - unreliable"}
    observed_x = float((coords[2] * weights).sum() / weight_sum)
    shift_mm = abs(observed_x - center_x) * float(spacing_mm[2])
    return {"flag": bool(shift_mm >= threshold_mm), "mm": float(shift_mm), "label": "heuristic estimate"}
