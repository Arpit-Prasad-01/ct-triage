"""Optional local SLM note generation with conservative fallback."""
from __future__ import annotations

import json
import urllib.request

from ..schemas import Metrics, Note, Urgency
from .report import build_template_note


def _numbers(metrics: Metrics) -> list[str]:
    numbers = []
    if metrics.estimated_volume_cm3 is not None:
        numbers.append(f"{metrics.estimated_volume_cm3:.3f}")
    if metrics.midline_shift_mm_estimate is not None:
        numbers.append(f"{metrics.midline_shift_mm_estimate:.3f}")
    numbers.extend(f"{value:.3f}" for value in metrics.subtype_probabilities.values())
    return numbers


def _valid_payload(payload, template: Note, metrics: Metrics) -> bool:
    if not isinstance(payload, dict) or not all(isinstance(payload.get(key), str) for key in ("en", "hi", "whatsapp")):
        return False
    if len(payload["whatsapp"]) > 400:
        return False
    combined = " ".join(payload[key] for key in ("en", "hi", "whatsapp"))
    return all(number in combined for number in _numbers(metrics))


def generate_note(findings, metrics: Metrics, urgency: Urgency, settings) -> Note:
    template = build_template_note(findings, metrics, urgency)
    if not settings.slm_enabled or settings.offline is True:
        return template
    prompt = {
        "findings": [finding.model_dump() for finding in findings],
        "metrics": metrics.model_dump(),
        "urgency": urgency.model_dump(),
        "required_keys": ["en", "hi", "whatsapp"],
    }
    try:
        request = urllib.request.Request(
            f"{settings.ollama_host.rstrip('/')}/api/generate",
            data=json.dumps({"model": settings.slm_model, "prompt": json.dumps(prompt), "format": "json", "stream": False}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            outer = json.loads(response.read())
        payload = json.loads(outer.get("response", "{}"))
        if _valid_payload(payload, template, metrics):
            return Note(**payload, generator="slm", schema_valid=True)
    except Exception:
        pass
    return template
