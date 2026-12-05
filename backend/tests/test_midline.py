import numpy as np

from app.pipeline.midline import estimate_midline_shift


def test_midline_heuristic_measures_known_shift_in_mm():
    array = np.zeros((3, 20, 20), dtype=np.float32)
    array[:, 8:12, 14:18] = 10
    result = estimate_midline_shift(array, (5, 1, 1), threshold_mm=2)
    assert result["label"] == "heuristic estimate"
    assert result["flag"] is True
    assert result["mm"] > 2


def test_uniform_volume_is_unreliable_not_normal():
    result = estimate_midline_shift(np.ones((3, 20, 20), dtype=np.float32), (5, 1, 1))
    assert result["flag"] is None
    assert result["mm"] is None
    assert "unreliable" in result["label"]
