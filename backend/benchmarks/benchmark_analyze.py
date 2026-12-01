"""Benchmark full analyze() on 30 and 200 supplied/repeated slices.

No model or input data is created. Repeated slices are disclosed when used.
Segmentation is excluded because it is not integrated into analyze().
"""
from __future__ import annotations
import argparse
import json
import platform
import sys
import time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.pipeline import analyze


def _stats(values):
    values = np.asarray(values, dtype=float)
    return {"median_ms": float(np.median(values)), "min_ms": float(values.min()), "max_ms": float(values.max())}


def _expanded(files, count):
    if len(files) >= count:
        return files[:count], False
    return [files[i % len(files)] for i in range(count)], True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs="+", required=True)
    parser.add_argument("--modality", choices=["auto", "CT", "MRI"], default="CT")
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    files = [Path(item) for item in args.files]
    if args.warmup < 0 or args.repeats < 1:
        raise SystemExit("warmup must be >=0 and repeats must be positive")
    output = {"environment": {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()}, "warmup_runs": args.warmup, "repeats": args.repeats, "runs": {}, "segmentation": "excluded from analyze(); no registry/analyze() integration"}
    for count in (30, 200):
        batch, repeated = _expanded(files, count)
        timings = []
        pipeline_latencies = []
        try:
            for _ in range(args.warmup):
                analyze(batch, modality=args.modality)
            for _ in range(args.repeats):
                start = time.perf_counter()
                result = analyze(batch, modality=args.modality)
                timings.append((time.perf_counter() - start) * 1000)
                pipeline_latencies.append(result.latency_ms.total)
            output["runs"][str(count)] = {"status": "measured", "input_files_supplied": len(files), "slice_count_requested": count, "repeated_slices": repeated, "timing": _stats(timings), "pipeline_latency_total_ms": _stats(pipeline_latencies), "warnings_count": len(result.warnings)}
        except Exception as exc:
            output["runs"][str(count)] = {"status": "NOT RUN", "input_files_supplied": len(files), "slice_count_requested": count, "repeated_slices": repeated, "reason": type(exc).__name__}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
