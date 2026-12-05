"""Compare unchanged multidisease DICOM and training-JPG preprocessing.

DICOM path is the existing raw HU/255 path without a window. Training path is
JPG grayscale /255, repeated to 3 channels, antialias bilinear resize, and
ImageNet normalization. Pairs are ordinally matched only; this script does not
infer that the files represent identical pixels or studies. Equivalence stays
UNKNOWN unless a future documented reference establishes it.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.pipeline.dicom_io import read_inputs
from app.pipeline.preprocess import preprocess_volume
from app.modules.ct_multidisease import CTMultidiseaseModule
from app.modules.base import softmax

MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)


def training_jpg(path: Path) -> np.ndarray:
    image = Image.open(path).convert("L")
    array = np.asarray(image, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(array).unsqueeze(0).repeat(3, 1, 1).unsqueeze(0)
    resized = F.interpolate(tensor, size=(224, 224), mode="bilinear", align_corners=False, antialias=True).squeeze(0)
    return ((resized - MEAN) / STD).numpy().astype(np.float32)


def scores(session, input_name: str, tensor: np.ndarray) -> np.ndarray:
    logits = np.asarray(session.run(None, {input_name: tensor[None].astype(np.float32)})[0], dtype=np.float32)
    return softmax(logits)[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dicom-dir", required=True)
    parser.add_argument("--jpg-dir", required=True)
    parser.add_argument("--model-dir", default="models")
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    dicoms = sorted(path for path in Path(args.dicom_dir).rglob("*") if path.is_file())
    jpgs = sorted(path for path in Path(args.jpg_dir).rglob("*") if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not dicoms or not jpgs:
        raise SystemExit("NOT RUN: both DICOM and JPG inputs are required")
    module = CTMultidiseaseModule(Path(args.model_dir))
    session = module._load() if module.available() else None
    input_name = session.get_inputs()[0].name if session else None
    rows = []
    for index, (dicom_path, jpg_path) in enumerate(zip(dicoms, jpgs)):
        try:
            dicom_volume = read_inputs([dicom_path])
            dicom_tensor, warnings = preprocess_volume(dicom_volume, model_group="ct_multidisease")
            jpg_tensor = training_jpg(jpg_path)
            diff = np.abs(dicom_tensor[0] - jpg_tensor)
            row = {"slice_index": index, "input_max_abs_diff": float(diff.max()), "input_mean_abs_diff": float(diff.mean()), "score_difference": None, "warnings": warnings}
            if session:
                row["score_difference"] = (scores(session, input_name, dicom_tensor[0]) - scores(session, input_name, jpg_tensor)).tolist()
            rows.append(row)
        except Exception as exc:
            rows.append({"slice_index": index, "status": "NOT RUN", "reason": type(exc).__name__})
    result = {
        "status": "UNKNOWN",
        "equivalence": "UNKNOWN; ordinal pairs do not prove same input domain or same study",
        "dicom_path": "raw HU/255 without CT window; behavior unchanged",
        "training_path": "JPG grayscale /255, 3-channel copy, antialias resize, ImageNet normalization",
        "model_score_status": "measured" if session else "NOT RUN: model unavailable",
        "paired_slices_compared": len(rows),
        "slices": rows,
        "output_policy": "no paths, identifiers, or DICOM metadata",
    }
    text = json.dumps(result, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
