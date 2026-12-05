"""Evaluate heuristic midline flags against an explicit, documented label file.

Expected JSON: list of objects with case_id, volume_npy, spacing_mm, and
midline_shift whose value is bool or integer 0/1. No CQ500 schema is inferred.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from app.pipeline.midline import estimate_midline_shift


def _strict_label(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise ValueError("midline_shift must be bool or integer 0/1")


def evaluate_rows(rows: list[dict], label_source: str = "") -> dict:
    required = {"case_id", "volume_npy", "spacing_mm", "midline_shift"}
    if not isinstance(rows, list) or any(not isinstance(row, dict) or not required <= row.keys() for row in rows):
        raise ValueError("UNKNOWN label format: expected case_id, volume_npy, spacing_mm, midline_shift")
    y = []
    pred = []
    for row in rows:
        label = _strict_label(row["midline_shift"])
        out = estimate_midline_shift(np.load(row["volume_npy"]), row["spacing_mm"])
        if out["flag"] is None:
            continue
        y.append(label)
        pred.append(bool(out["flag"]))
    tp = sum(actual and guess for actual, guess in zip(y, pred))
    tn = sum((not actual) and (not guess) for actual, guess in zip(y, pred))
    fp = sum((not actual) and guess for actual, guess in zip(y, pred))
    fn = sum(actual and (not guess) for actual, guess in zip(y, pred))
    positives = sum(y)
    negatives = len(y) - positives
    return {
        "n_total": len(rows), "n_used": len(y), "n_excluded": len(rows) - len(y),
        "TP": tp, "TN": tn, "FP": fp, "FN": fn,
        "sensitivity": (tp / positives) if positives else None,
        "specificity": (tn / negatives) if negatives else None,
        "label_source": label_source, "mm_label": "heuristic estimate",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", required=True)
    args = parser.parse_args()
    try:
        result = evaluate_rows(json.loads(Path(args.labels).read_text()), args.labels)
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        raise SystemExit(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
