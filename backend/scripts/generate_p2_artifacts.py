"""Generate sanitized P2 test-log/failure-gallery markdown from real outputs.

The script never discovers files or DICOM metadata. It only copies approved
scalar fields from operator-supplied JSON, so missing input is NOT RUN rather
than an invented result.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-json", required=True, help="sanitized command/result JSON")
    parser.add_argument("--failure-json", required=True, help="sanitized failure rows JSON")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    test = json.loads(Path(args.test_json).read_text(encoding="utf-8"))
    failures = json.loads(Path(args.failure_json).read_text(encoding="utf-8"))
    if not isinstance(test, dict) or not isinstance(failures, list):
        raise SystemExit("NOT RUN: expected one JSON object and one JSON list")
    lines = ["# P2 generated test log", "", f"- status: {test.get('status', 'NOT RUN')}", f"- command_label: {test.get('command_label', 'UNKNOWN')}", f"- passed: {test.get('passed', 'NOT RUN')}", f"- failed: {test.get('failed', 'NOT RUN')}", f"- warnings: {test.get('warnings', 'UNKNOWN')}", "", "# P2 failure gallery", "", f"- status: {'MEASURED' if failures else 'NOT RUN'}", f"- rows: {len(failures)}"]
    for index, row in enumerate(failures, 1):
        if not isinstance(row, dict):
            raise SystemExit("NOT RUN: failure rows must be objects")
        lines.extend([f"", f"## Case {index}", f"- category: {row.get('category', 'UNKNOWN')}", f"- expected: {row.get('expected', 'UNKNOWN')}", f"- observed: {row.get('observed', 'UNKNOWN')}", f"- review_status: {row.get('review_status', 'NOT RUN')}"])
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "generated_from_supplied_json", "failure_rows": len(failures), "output_policy": "no paths, identifiers, or DICOM metadata"}, indent=2))


if __name__ == "__main__":
    main()
