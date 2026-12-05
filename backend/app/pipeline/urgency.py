"""Safe urgency policy evaluation. Policy expressions are never eval()'d."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from ..schemas import Finding, Metrics, Urgency


def _tokens(expression: str):
    return re.findall(r"\(|\)|>=|<=|==|>|<|\bnot\b|\band\b|\bor\b|[A-Za-z_][A-Za-z0-9_]*|[-+]?\d+(?:\.\d+)?", expression)


def _evaluate(expression: str, values: dict[str, object]) -> bool:
    tokens = _tokens(expression)
    position = 0

    def primary():
        nonlocal position
        if position >= len(tokens):
            return False
        token = tokens[position]
        if token == "(":
            position += 1
            result = disjunction()
            if position < len(tokens) and tokens[position] == ")":
                position += 1
            return result
        position += 1
        if token in {"not"}:
            return not primary()
        if position < len(tokens) and tokens[position] in {">=", "<=", "==", ">", "<"}:
            op = tokens[position]
            position += 1
            right_token = tokens[position] if position < len(tokens) else "0"
            right = float(right_token) if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", right_token) else float(values.get(right_token, 0.0))
            position += 1
            left = float(values.get(token, 0.0))
            return {">=": left >= right, "<=": left <= right, "==": left == right, ">": left > right, "<": left < right}[op]
        return bool(values.get(token, False))

    def conjunction():
        nonlocal position
        result = primary()
        while position < len(tokens) and tokens[position] == "and":
            position += 1
            result = result and primary()
        return result

    def disjunction():
        nonlocal position
        result = conjunction()
        while position < len(tokens) and tokens[position] == "or":
            position += 1
            result = result or conjunction()
        return result

    return bool(disjunction()) if tokens else False


def evaluate_urgency(
    findings: list[Finding],
    metrics: Metrics | dict,
    policy_path: Path,
    warnings: list[str] | None = None,
) -> Urgency:
    policy = yaml.safe_load(Path(policy_path).read_text(encoding="utf-8"))
    metrics_dict = metrics if isinstance(metrics, dict) else metrics.model_dump()
    positive_ids = {finding.id for finding in findings if finding.positive}
    values = {finding_id: finding_id in positive_ids for finding_id in positive_ids}
    values.update({finding_id: finding_id in positive_ids for finding_id in {f.id for f in findings}})
    values["no_positive_findings"] = not positive_ids
    # Policy names for the MRI tumour group. A tumour class wins over "no_tumor".
    values["mri_tumor"] = any(
        item.startswith("mri_tumor_") and item != "mri_tumor_no_tumor" for item in positive_ids
    )
    values["no_tumor"] = "mri_tumor_no_tumor" in positive_ids and not values["mri_tumor"]
    values["multidisease_window_unverified"] = any(
        "ct_multidisease" in warning and "window is not verified" in warning
        for warning in (warnings or [])
    )
    values["hemorrhage_volume_cm3"] = metrics_dict.get("estimated_volume_cm3") or 0.0
    values["hemorrhage_volume_cm3_large"] = float(policy.get("hemorrhage_volume_cm3_large", 30))
    labels = policy.get("labels", {})
    for rule in policy.get("rules", []):
        if any(_evaluate(expression, values) for expression in rule.get("when_any", [])):
            level = rule["level"]
            label = labels[level]
            return Urgency(level=level, label_en=label["en"], label_hi=label["hi"])
    label = labels.get("NORMAL", {"en": "No positive finding detected (not a clearance)", "hi": "कोई सकारात्मक निष्कर्ष नहीं (यह क्लीयरेंस नहीं है)"})
    return Urgency(level="NORMAL", label_en=label["en"], label_hi=label["hi"])
