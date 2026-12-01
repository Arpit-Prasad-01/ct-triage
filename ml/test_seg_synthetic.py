"""Synthetic CPU test for the complete ct_ich_seg train/eval/export path."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_ich_seg import evaluate
from export_ich_seg_onnx import export
from report_val_dice_per_scan import report_val
from train_ich_seg import train


def make_scan(path: Path, seed: int, native: bool):
    rng = np.random.default_rng(seed)
    slices = 4
    height = width = 32
    image = rng.integers(0, 255, size=(slices, 3, height, width), dtype=np.uint8)
    mask = np.zeros((slices, height, width), dtype=np.uint8)
    mask[:, 10:18, 12:20] = 1
    payload = {"img": image, "mask": mask, "slice_index": np.arange(slices), "zooms": np.asarray([5.0, 0.5, 0.5])}
    if native:
        native_mask = np.zeros((slices, 64, 64), dtype=np.uint8)
        native_mask[:, 20:36, 24:40] = 1
        payload["mask_native"] = native_mask
    np.savez(path, **payload)


def test_train_evaluate_export_end_to_end(tmp_path):
    data = tmp_path / "seg_slices"
    data.mkdir()
    make_scan(data / "train__SYN-TRAIN.npz", 1, False)
    make_scan(data / "val__SYN-VAL.npz", 2, True)
    make_scan(data / "test__SYN-TEST.npz", 3, True)
    (data / "seg_split.json").write_text(json.dumps({"train": ["SYN-TRAIN"], "val": ["SYN-VAL"], "test": ["SYN-TEST"]}), encoding="utf-8")
    out = tmp_path / "run"
    train(type("Args", (), {"data": str(data), "out": str(out), "epochs": 1, "batch": 2, "lr": 1e-3, "workers": 0, "base_channels": 4, "seed": 7, "cpu": True})())
    assert (out / "best.pt").exists()
    metrics_path = tmp_path / "metrics.json"
    result = evaluate(type("Args", (), {"data": str(data), "checkpoint": str(out / "best.pt"), "out": str(metrics_path), "batch": 2, "seed": 7, "cpu": True})())
    assert result["threshold_selected_on"] == "val"
    assert result["test_scans"] and result["test_CT-108"] is None
    val_report = report_val(type("Args", (), {"data": str(data), "checkpoint": str(out / "best.pt"), "out": str(tmp_path / "val.json"), "threshold": 0.5, "batch": 2, "seed": 7, "cpu": True})())
    assert val_report["split"] == "val"
    assert "test" not in val_report
    export_dir = tmp_path / "models"
    onnx_path, card_path = export(out / "best.pt", export_dir, input_size=32, seed=7)
    assert onnx_path.exists()
    card = json.loads(card_path.read_text(encoding="utf-8"))
    assert card["model_group"] == "ct_ich_seg"
    assert card["metrics"] == {}
    assert card["parity_status"] in {"passed", "not run"}
    if card["parity_status"] == "not run":
        assert card["parity_max_abs_diff"]["mask_logits"] is None
