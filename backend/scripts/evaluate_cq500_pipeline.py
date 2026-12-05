"""Run existing CT ICH pipeline on labelled local CQ500 studies.

No model, threshold, preprocessing, or aggregation is changed. Output omits
paths, DICOM metadata, and CSV names; studies are reported by ordinal only.
The saved score is treated as an external P1 artifact and is not accuracy
validation of this pipeline.
"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.pipeline import analyze


def _files(study_dir: Path):
    return sorted(path for path in study_dir.rglob("*") if path.is_file())


def _float_or_none(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--studies", required=True, help="folder containing one DICOM subfolder per study")
    parser.add_argument("--predictions", default="data/cq500_study_predictions.csv")
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    root = Path(args.studies)
    csv_path = Path(args.predictions)
    study_dirs = sorted(path for path in root.iterdir() if path.is_dir())
    if not study_dirs:
        raise SystemExit("NOT RUN: no study subfolders found")
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    required = {"name", "y_any", "max_any", "topk_mean_any"}
    if not rows or not required <= set(rows[0]):
        raise SystemExit("NOT RUN: predictions CSV missing required columns name,y_any,max_any,topk_mean_any")
    by_name = {row["name"]: row for row in rows}
    output = []
    for index, study_dir in enumerate(study_dirs, 1):
        files = _files(study_dir)
        row = by_name.get(study_dir.name)
        if row is None:
            output.append({"study_index": index, "status": "NOT RUN", "reason": "no matching prediction row", "slice_count": len(files)})
            continue
        try:
            result = analyze(files, modality="CT")
            finding = next((item for item in result.findings if item.id == "ct_ich_any"), None)
            pipeline_score = finding.probability if finding else None
            saved_score = _float_or_none(row["max_any"])
            output.append({
                "study_index": index,
                "status": "measured",
                "slice_count": result.series.num_slices,
                "pipeline_score_any": pipeline_score,
                "saved_max_any": saved_score,
                "difference_pipeline_minus_saved": (pipeline_score - saved_score) if pipeline_score is not None and saved_score is not None else None,
                "label_positive": row["y_any"],
                "pipeline_positive": finding.positive if finding else None,
                "urgency": result.urgency.model_dump(),
                "warnings": result.warnings,
            })
        except Exception as exc:
            output.append({"study_index": index, "status": "NOT RUN", "slice_count": len(files), "reason": type(exc).__name__})
    report = {
        "studies": output,
        "score_note": "saved score is from P1 best.pt evaluation; its series is UNKNOWN. ONNX file, preprocessing, or series differences can change the score. This script makes no accuracy claim.",
        "thresholds": "existing backend ct_ich_cls thresholds; not changed",
        "output_policy": "study ordinals only; no names, paths, or DICOM metadata",
    }
    text = json.dumps(report, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
