r"""Run a folder-based CT-Triage test pack without network access.

Usage from PowerShell:
    .venv\Scripts\python scripts\run_testpack.py --pack .\testpack --out $env:TEMP\ct-testpack
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path
from typing import Any


IDENTIFIER_KEYS = {
    "patientname", "patientid", "patientbirthdate", "patientdob", "birthdate", "dob",
}
SUBTYPES = ("subdural", "epidural", "intraparenchymal", "intraventricular", "subarachnoid")


def _normalise_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def contains_patient_identifier(value: Any) -> bool:
    """Check keys recursively without printing or persisting the value."""
    if isinstance(value, dict):
        if any(_normalise_key(str(key)) in IDENTIFIER_KEYS for key in value):
            return True
        return any(contains_patient_identifier(item) for item in value.values())
    if isinstance(value, list):
        return any(contains_patient_identifier(item) for item in value)
    return False


def _finding_positive(result: dict[str, Any], finding_id: str) -> bool:
    return any(item.get("id") == finding_id and item.get("positive") is True for item in result.get("findings", []))


def _expected_pairs(expected: str) -> dict[str, int]:
    pairs: dict[str, int] = {}
    for key, value in re.findall(r"([a-zA-Z_]+)\s*=\s*([01])", expected.lower()):
        pairs[key] = int(value)
    return pairs


def match_expected(expected: str, result: dict[str, Any] | None = None, actual: str = "") -> str:
    """Return MATCH, MISMATCH, UNKNOWN, or MATCH for an expected error case."""
    text = expected.strip()
    upper = text.upper()
    if upper == "UNKNOWN":
        return "UNKNOWN"
    if result is None:
        return "MATCH" if actual.startswith("ERROR:") else "MISMATCH"
    if any(token in text.lower() for token in ("non-dicom", "single-slice", "error")):
        return "MISMATCH"
    pairs = _expected_pairs(text)
    if not pairs:
        return "MISMATCH"
    checks: list[bool] = []
    for key, expected_value in pairs.items():
        if key == "any_ich":
            finding_id = "ct_ich_any"
        elif key in SUBTYPES:
            finding_id = f"ct_ich_{key}"
        else:
            checks.append(False)
            continue
        checks.append(_finding_positive(result, finding_id) == bool(expected_value))
    return "MATCH" if checks and all(checks) else "MISMATCH"


def _result_actual(result: dict[str, Any]) -> str:
    positive = [str(item.get("id")) for item in result.get("findings", []) if item.get("positive") is True]
    urgency = result.get("urgency", {}).get("level", "UNKNOWN")
    latency = result.get("latency_ms", {}).get("total", "not calculated")
    warnings = result.get("warnings") or []
    warning_text = " | ".join(str(item) for item in warnings) if warnings else "none"
    positive_text = ",".join(positive) if positive else "none"
    return f"positive={positive_text}; urgency={urgency}; latency_ms={latency}; warnings={warning_text}"


def _error_actual(exc: BaseException) -> str:
    message = str(exc).replace("\r", " ").replace("\n", " ").strip()
    message = message[:180]
    return f"ERROR: {type(exc).__name__}: {message}"


def _is_expected_error(expected: str) -> bool:
    lowered = expected.strip().lower()
    return lowered == "error" or "non-dicom" in lowered or "single-slice" in lowered or lowered.startswith("error:")


def _load_analyze():
    from app.pipeline.orchestrator import analyze
    return analyze


def _run_case(case_dir: Path, expected: str) -> tuple[str, str, dict[str, Any] | None]:
    files = sorted(path for path in case_dir.iterdir() if path.is_file())
    try:
        result = _load_analyze()(files, modality="auto").to_json_dict()
        if contains_patient_identifier(result):
            raise RuntimeError("patient identifier detected; result was not saved")
        actual = _result_actual(result)
        match = match_expected(expected, result=result, actual=actual)
        return actual, match, result
    except Exception as exc:  # the pack must continue after every case
        actual = _error_actual(exc)
        match = match_expected(expected, result=None, actual=actual) if _is_expected_error(expected) else ("UNKNOWN" if expected.strip().upper() == "UNKNOWN" else "MISMATCH")
        if type(exc).__name__ != "PipelineError" and match == "MATCH":
            match = "MISMATCH"  # a crash is not a correct rejection
        return actual, match, None


def _find_case(pack: Path, set_name: str, case_id: str) -> Path:
    set_dir = pack / set_name
    if not set_dir.is_dir():
        raise FileNotFoundError(f"missing set folder: {set_name}")
    direct = set_dir / case_id
    if direct.is_dir():
        return direct
    for candidate in set_dir.iterdir():
        if candidate.is_dir() and candidate.name == case_id:
            return candidate
    raise FileNotFoundError(f"missing case folder: {set_name}/{case_id}")


def _write_summary(out: Path, rows: list[dict[str, str]]) -> None:
    counts = {key: sum(row["match"] == key for row in rows) for key in ("MATCH", "MISMATCH", "UNKNOWN")}
    counts["ERROR"] = sum(row["actual"].startswith("ERROR:") for row in rows)
    lines = ["# Test-pack summary", "", f"Cases: {len(rows)}", "", "| Result | Count |", "|---|---:|"]
    lines.extend(f"| {key} | {value} |" for key, value in counts.items())
    lines.extend(["", "## Set-wise", "", "| Set | Cases | MATCH | MISMATCH | UNKNOWN | ERROR |", "|---|---:|---:|---:|---:|---:|"])
    for set_name in sorted({row["set"] for row in rows}):
        subset = [row for row in rows if row["set"] == set_name]
        lines.append(f"| {set_name} | {len(subset)} | {sum(row['match'] == 'MATCH' for row in subset)} | {sum(row['match'] == 'MISMATCH' for row in subset)} | {sum(row['match'] == 'UNKNOWN' for row in subset)} | {sum(row['actual'].startswith('ERROR:') for row in subset)} |")
    lines.extend(["", f"The sample ({len(rows)} cases) is small and is not a performance metric."])
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_gallery(out: Path, rows: list[dict[str, str]]) -> None:
    lines = ["# Failure gallery", "", "| Case | Expected | Actual | Why UNKNOWN |", "|---|---|---|---|"]
    for row in rows:
        if row["match"] not in {"MISMATCH"} and not row["actual"].startswith("ERROR:"):
            continue
        why = "UNKNOWN" if row["expected"].strip().upper() == "UNKNOWN" else "not established by this test pack"
        lines.append(f"| {row['case_id']} | {row['expected']} | {row['actual'].replace('|', '/')} | {why} |")
    (out / "failure_gallery.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(pack: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    expected_path = pack / "expected.csv"
    with expected_path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"case_id", "set", "source_dataset", "num_slices", "expected", "notes"}
        if not required.issubset(reader.fieldnames or set()):
            raise ValueError(f"expected.csv must contain: {', '.join(sorted(required))}")
        rows: list[dict[str, str]] = []
        for item in reader:
            case_id = item["case_id"].strip()
            set_name = item["set"].strip()
            expected = item["expected"].strip()
            case_dir = _find_case(pack, set_name, case_id)
            actual, match, result = _run_case(case_dir, expected)
            if result is not None:
                (out / f"{case_id}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            rows.append({"case_id": case_id, "set": set_name, "source_dataset": item["source_dataset"], "num_slices": item["num_slices"], "expected": expected, "actual": actual, "match": match, "notes": item["notes"]})
    with (out / "TESTLOG.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case_id", "set", "source_dataset", "num_slices", "expected", "actual", "match", "notes"])
        writer.writeheader()
        writer.writerows(rows)
    _write_summary(out, rows)
    _write_gallery(out, rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CT-Triage test pack")
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "ct-triage-testpack")
    args = parser.parse_args()
    run(args.pack, args.out)
    print(f"TESTLOG.csv: {args.out / 'TESTLOG.csv'}")
    print(f"summary.md: {args.out / 'summary.md'}")
    print(f"failure_gallery.md: {args.out / 'failure_gallery.md'}")


if __name__ == "__main__":
    main()
