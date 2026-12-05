"""Create visual checks for three operator-supplied DICOM scans.

Training source is origin/main/ml/train_multidisease.py: grayscale JPG /255,
3-channel copy, antialias bilinear resize, ImageNet normalization. The current
DICOM path uses raw HU/255 for this model group without a CT window. Therefore
40 HU and 70 HU would enter approximately 0.156863 and 0.274510 before the
later normalization. This tool only visualizes/reports evidence and does not
change that behavior.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.pipeline.dicom_io import read_inputs
from app.pipeline.preprocess import preprocess_volume


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dicom", nargs=3, help="three DICOM file paths")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, path in enumerate(args.dicom, 1):
        volume = read_inputs([path])
        x, warnings = preprocess_volume(volume, model_group="ct_multidisease")
        vis = np.clip(x[:, 0] * 0.229 + 0.485, 0, 1)
        Image.fromarray((vis[0] * 255).astype("uint8")).save(out / f"sample_{i}.png")
        hu = volume.array.astype(np.float32)
        rows.append({
            "path_supplied": str(path),
            "shape": list(x.shape),
            "hu_min": float(np.min(hu)), "hu_max": float(np.max(hu)),
            "raw_hu_div_255_min": float(np.min(hu) / 255.0),
            "raw_hu_div_255_max": float(np.max(hu) / 255.0),
            "warnings": warnings,
        })
    print(json.dumps({
        "samples": rows,
        "training_source": "origin/main/ml/train_multidisease.py",
        "evidence": "Current DICOM path is raw HU/255 without a CT window; 40 HU -> 0.156863 and 70 HU -> 0.274510 before normalization.",
        "status": "VISUAL_ONLY; DICOM-vs-training input-domain equivalence UNKNOWN",
        "behavior_change": "NOT MADE; keep unverified or skip this module on DICOM until owner confirms policy",
    }, indent=2))


if __name__ == "__main__":
    main()
