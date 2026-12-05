"""Compare unchanged backend ICH preprocessing with origin/main training/eval.

The training path mirrors origin/main/ml/train_ich_cls.py: DICOM HU, three
windows, antialias bilinear 224, ImageNet normalization. Results contain only
study/slice ordinals, not paths, names, or DICOM metadata.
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
from app.modules.ct_ich_cls import CTICHModule
from app.modules.base import sigmoid

WINDOWS = ((80.0, 40.0), (200.0, 80.0), (2800.0, 600.0))
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)


def training_slice(path: Path) -> np.ndarray:
    import pydicom
    ds = pydicom.dcmread(path)
    slope = float(getattr(ds, "RescaleSlope", 1) or 1)
    intercept = float(getattr(ds, "RescaleIntercept", 0) or 0)
    hu = ds.pixel_array.astype(np.float32) * slope + intercept
    channels = []
    for width, level in WINDOWS:
        low, high = level - width / 2.0, level + width / 2.0
        channels.append(np.clip((hu - low) / (high - low), 0, 1))
    tensor = torch.from_numpy(np.stack(channels).astype(np.float32)).unsqueeze(0)
    resized = F.interpolate(tensor, size=(224, 224), mode="bilinear", align_corners=False, antialias=True).squeeze(0)
    return ((resized - MEAN) / STD).numpy().astype(np.float32)


def model_score(session, input_name: str, tensor: np.ndarray) -> float:
    logits = np.asarray(session.run(None, {input_name: tensor[None].astype(np.float32)})[0], dtype=np.float32)
    return float(sigmoid(logits)[0, 0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--studies", required=True)
    parser.add_argument("--model-dir", default="models")
    parser.add_argument("--output", default="")
    parser.add_argument("--visual-dir", required=True, help="three PNGs are written with ordinal filenames")
    args = parser.parse_args()
    study_dirs = sorted(path for path in Path(args.studies).iterdir() if path.is_dir())
    if not study_dirs:
        raise SystemExit("NOT RUN: no study subfolders found")
    visual_dir = Path(args.visual_dir)
    visual_dir.mkdir(parents=True, exist_ok=True)
    module = CTICHModule(Path(args.model_dir), agg="max")
    session = module._load() if module.available() else None
    input_name = session.get_inputs()[0].name if session else None
    result = {"studies": [], "model_score_status": "measured" if session else "NOT RUN: model unavailable", "source_training": "origin/main/ml/train_ich_cls.py", "pipeline_source": "backend/app/pipeline/preprocess.py"}
    for study_index, study_dir in enumerate(study_dirs, 1):
        files = sorted(path for path in study_dir.rglob("*") if path.is_file())
        try:
            volume = read_inputs(files)
            pipeline, warnings = preprocess_volume(volume, model_group="ct_ich_cls")
        except Exception as exc:
            result["studies"].append({"study_index": study_index, "status": "NOT RUN", "reason": type(exc).__name__})
            continue
        slices = []
        for slice_index, path in enumerate(files):
            try:
                source = training_slice(path)
                one = read_inputs([path])
                pipeline_one, _ = preprocess_volume(one, model_group="ct_ich_cls")
                pipe = pipeline_one[0]
                diff = np.abs(source - pipe)
                entry = {"slice_index": slice_index, "input_max_abs_diff": float(diff.max()), "input_mean_abs_diff": float(diff.mean()), "score_difference": None}
                if session:
                    entry["score_difference"] = model_score(session, input_name, pipe) - model_score(session, input_name, source)
                slices.append(entry)
                if len(result["studies"]) < 3 and slice_index == 0:
                    display = np.clip((source[0] * 0.229 + 0.485), 0, 1)
                    Image.fromarray((display * 255).astype("uint8")).save(visual_dir / f"study_{study_index:03d}.png")
            except Exception:
                continue
        result["studies"].append({"study_index": study_index, "status": "measured", "slice_count": len(slices), "slices": slices, "warnings": warnings, "visual_check": "PNG written for first three studies when a readable slice exists"})
    text = json.dumps(result, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
