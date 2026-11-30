"""Benchmark ct_ich_seg stages and optional full-pipeline timing.

The input NPY must contain HU arrays with shape (N,H,W). No model or input data
is created by this script. Missing real weights are reported as unavailable.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.modules.ct_ich_seg import (  # noqa: E402
    CTICHSegModule,
    postprocess_logits,
    preprocess_seg_hu,
)


def _median_ms(values):
    return float(np.median(np.asarray(values, dtype=np.float64)))


def _timed_stages(module, hu, native_size, repeats):
    preprocess_times, inference_times, postprocess_times = [], [], []
    session = module._load()
    for _ in range(repeats):
        start = time.perf_counter()
        model_input = preprocess_seg_hu(hu)
        preprocess_times.append((time.perf_counter() - start) * 1000.0)

        start = time.perf_counter()
        logits = session.run([module.output_name], {module.input_name: model_input})[0]
        inference_times.append((time.perf_counter() - start) * 1000.0)

        start = time.perf_counter()
        postprocess_logits(logits, native_size, module.threshold)
        postprocess_times.append((time.perf_counter() - start) * 1000.0)
    return {
        "median_preprocessing_ms": _median_ms(preprocess_times),
        "median_session_run_ms": _median_ms(inference_times),
        "median_postprocessing_ms": _median_ms(postprocess_times),
        "repeats": repeats,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--input-npy", required=True, help="HU NPY with (N,H,W) arrays")
    parser.add_argument("--native-size", nargs=2, type=int, default=(256, 256), metavar=("H", "W"))
    parser.add_argument("--pipeline-files", nargs="*", default=[], help="Optional files passed to analyze()")
    parser.add_argument("--modality", default="CT", choices=["auto", "CT", "MRI"])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    hu = np.load(args.input_npy)
    if hu.ndim != 3:
        raise SystemExit(f"input must have shape (N,H,W) HU, got {hu.shape}")
    if args.repeats < 1:
        raise SystemExit("--repeats must be positive")
    native_size = (int(args.native_size[0]), int(args.native_size[1]))

    module = CTICHSegModule(Path(args.model_dir))
    result = {
        "model_available": module.available(),
        "slices_available": int(hu.shape[0]),
        "native_size": list(native_size),
        "runs": {},
        "full_pipeline": {
            "status": "NOT RUN",
            "segmentation": "excluded from analyze(); no registry/analyze() integration",
        },
    }
    if not module.available():
        result["model_status"] = "unavailable; no segmentation stage timing started"
    else:
        for count in (30, 200):
            if hu.shape[0] < count:
                result["runs"][str(count)] = {"status": "NOT RUN", "reason": "fewer input slices"}
                continue
            result["runs"][str(count)] = {
                "status": "measured",
                **_timed_stages(module, hu[:count], native_size, args.repeats),
            }

    if args.pipeline_files:
        from app.pipeline import analyze

        timings = []
        for _ in range(args.repeats):
            start = time.perf_counter()
            analyze(args.pipeline_files, modality=args.modality)
            timings.append((time.perf_counter() - start) * 1000.0)
        result["full_pipeline"] = {
            "status": "measured",
            "median_total_ms": _median_ms(timings),
            "repeats": args.repeats,
            "segmentation": "excluded from analyze(); no registry/analyze() integration",
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
