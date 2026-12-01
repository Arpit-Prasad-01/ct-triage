import numpy as np
import pytest
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("evaluate_midline_labels", Path(__file__).parents[1] / "scripts" / "evaluate_midline_labels.py")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
evaluate_rows = _module.evaluate_rows


def test_evaluator_counts_used_excluded_and_confusion(tmp_path):
    shifted = np.zeros((3, 20, 20), dtype=np.float32)
    shifted[:, 8:12, 14:18] = 10
    uniform = np.ones((3, 20, 20), dtype=np.float32)
    shifted_path = tmp_path / "shifted.npy"
    uniform_path = tmp_path / "uniform.npy"
    np.save(shifted_path, shifted)
    np.save(uniform_path, uniform)
    rows = [
        {"case_id": "a", "volume_npy": str(shifted_path), "spacing_mm": [5, 1, 1], "midline_shift": 1},
        {"case_id": "b", "volume_npy": str(uniform_path), "spacing_mm": [5, 1, 1], "midline_shift": False},
    ]
    result = evaluate_rows(rows, "labels.json")
    assert result["n_total"] == 2
    assert result["n_used"] == 1
    assert result["n_excluded"] == 1
    assert result["TP"] == 1 and result["TN"] == 0 and result["FP"] == 0 and result["FN"] == 0
    assert result["sensitivity"] == 1.0
    assert result["specificity"] is None


def test_evaluator_rejects_non_binary_labels(tmp_path):
    volume = tmp_path / "x.npy"
    np.save(volume, np.zeros((2, 4, 4), dtype=np.float32))
    row = [{"case_id": "x", "volume_npy": str(volume), "spacing_mm": [1, 1, 1], "midline_shift": "yes"}]
    with pytest.raises(ValueError, match="bool or integer 0/1"):
        evaluate_rows(row)
