"""Describe a candidate midline label file without inferring its schema.

Supports CSV and JSON containers only. It reports columns/keys, row count,
missing count, and coarse value types; it never prints row values, paths, or
DICOM metadata. It does not evaluate labels.
"""
from __future__ import annotations
import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def _kind(value):
    if value is None or value == "":
        return "missing"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int) and value in (0, 1):
        return "int_0_or_1"
    if isinstance(value, (int, float)):
        return "number_other"
    return "string_or_other"


def _describe_rows(rows):
    keys = sorted({key for row in rows if isinstance(row, dict) for key in row})
    columns = {}
    for key in keys:
        counts = Counter(_kind(row.get(key)) for row in rows if isinstance(row, dict))
        columns[key] = {"type_counts": dict(sorted(counts.items()))}
    return {"container": "rows", "row_count": len(rows), "columns": columns, "label_schema": "UNKNOWN; description only"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", required=True)
    args = parser.parse_args()
    path = Path(args.labels)
    try:
        if path.suffix.lower() == ".csv":
            with path.open(newline="", encoding="utf-8") as handle:
                result = _describe_rows(list(csv.DictReader(handle)))
        elif path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            rows = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
            result = _describe_rows(rows)
        else:
            raise ValueError("unsupported container; expected .csv or .json")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise SystemExit(f"NOT RUN: {exc}")
    result["source_path_output"] = "omitted"
    result["row_values_output"] = "omitted"
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
