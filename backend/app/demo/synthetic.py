"""Deterministic synthetic volumes for built-in demos only; never real patient data."""
from __future__ import annotations

import numpy as np

from app.pipeline.dicom_io import Volume

CASES = {"ct_subdural", "ct_midline", "ct_normal", "ct_multi", "mri_tumor"}


def synthetic_volume(case: str) -> Volume:
    if case not in CASES:
        raise ValueError(f"Unknown demo case: {case}")
    if case == "mri_tumor":
        array = np.zeros((1, 128, 128), dtype=np.float32)
        yy, xx = np.ogrid[:128, :128]
        array[0][(xx - 70) ** 2 + (yy - 65) ** 2 < 18 ** 2] = 2.0
        return Volume("MRI", array, (None, 1.0, 1.0), "demo", {"demo_case": case})
    array = np.full((30, 64, 64), 40.0, dtype=np.float32)
    if case == "ct_subdural":
        array[12:20, 8:18, 18:48] = 100.0
    elif case == "ct_midline":
        array[12:20, 20:44, 38:55] = 100.0
    elif case == "ct_multi":
        array[8:15, 18:32, 28:40] = 100.0
        array[16:23, 32:45, 42:54] = 130.0
    return Volume("CT", array, (5.0, 1.0, 1.0), "demo", {"demo_case": case})
