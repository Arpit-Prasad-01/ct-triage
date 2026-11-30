"""Compare P1 source-cell preparation with the unchanged P2 CT preprocessing.

Input is a synthetic or operator-supplied HU NPY with shape (N,H,W). The source
path follows ml/prepare_seg_data.py (windows, antialias bilinear 256, uint8
rounding, then training /255 + ImageNet normalization). The pipeline path calls
backend/app/pipeline/preprocess.py unchanged (224px PIL bilinear path). This
script only reports differences; it does not alter pipeline preprocessing.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.pipeline.dicom_io import Volume  # noqa: E402
from app.pipeline.preprocess import preprocess_volume  # noqa: E402

WINDOWS = [(80.0, 40.0), (200.0, 80.0), (2800.0, 600.0)]
MEAN = torch.tensor([0.485, 0.456, 0.406], dtype=torch.float32).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225], dtype=torch.float32).view(3, 1, 1)


def source_prepare(hu: np.ndarray) -> np.ndarray:
    """Reproduce the source-cell path, based on ml/prepare_seg_data.py."""
    tensor = torch.from_numpy(np.asarray(hu, dtype=np.float32))
    channels = torch.stack(
        [
            (tensor.clamp(level - width / 2.0, level + width / 2.0) - (level - width / 2.0)) / width
            for width, level in WINDOWS
        ],
        dim=1,
    )
    resized = F.interpolate(channels, size=(256, 256), mode="bilinear", align_corners=False, antialias=True)
    uint8_images = (resized.clamp(0, 1) * 255).round().byte()
    normalized = (uint8_images.float() / 255.0 - MEAN) / STD
    return normalized.numpy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-npy", required=True, help="HU NPY with shape (N,H,W)")
    args = parser.parse_args()
    hu = np.load(args.input_npy)
    if hu.ndim != 3:
        raise SystemExit(f"input must have shape (N,H,W) HU, got {hu.shape}")

    source = source_prepare(hu)
    pipeline, warnings = preprocess_volume(
        Volume("CT", hu.astype(np.float32), (1.0, 1.0, 1.0), "synthetic"),
        model_group="ct_ich_seg",
    )
    pipeline_t = torch.from_numpy(pipeline)
    pipeline_at_source_size = F.interpolate(pipeline_t, size=(256, 256), mode="bilinear", align_corners=False).numpy()
    diff = np.abs(source - pipeline_at_source_size)
    result = {
        "input_shape": list(hu.shape),
        "source_shape": list(source.shape),
        "pipeline_shape": list(pipeline.shape),
        "comparison_shape": list(pipeline_at_source_size.shape),
        "max_abs_diff_after_pipeline_resize": float(diff.max()) if diff.size else 0.0,
        "mean_abs_diff_after_pipeline_resize": float(diff.mean()) if diff.size else 0.0,
        "shape_match_before_comparison": source.shape == pipeline.shape,
        "status": "MATCH" if source.shape == pipeline.shape and np.array_equal(source, pipeline) else "MISMATCH",
        "source_path": "ml/prepare_seg_data.py:WINDOWS, F.interpolate(...256, antialias=True), round().byte(); ml/train_ich_seg.py:88,96",
        "pipeline_path": "backend/app/pipeline/preprocess.py:WINDOWS, _resize(...224 PIL bilinear), _normalise",
        "pipeline_warnings": warnings,
        "note": "Comparison only; pipeline preprocessing was not changed.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
