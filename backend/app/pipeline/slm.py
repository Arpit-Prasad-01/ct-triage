"""Optional local SLM gate; all user-facing note text remains deterministic."""
from __future__ import annotations
import json
import socket
import urllib.error
import urllib.request
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from ..schemas import Metrics, Note, Urgency
from .report import build_template_note

# The SLM is not allowed to write clinical prose. These IDs are inert bounded
# controls; findings, numbers, urgency, and disclaimer text remain code-owned.
ALLOWED_PHRASE_IDS = frozenset({"acknowledge_review", "include_metrics", "include_safety_disclaimer"})
PhraseId = Literal["acknowledge_review", "include_metrics", "include_safety_disclaimer"]

class AllowedSLMResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    phrase_ids: list[PhraseId] = Field(min_length=1, max_length=3)


def validate_phrase_payload(payload) -> tuple[bool, str]:
    """Return (accepted, reason) without ever accepting free-form text."""
    try:
        response = AllowedSLMResponse.model_validate(payload)
    except (ValidationError, TypeError):
        return False, "schema"
    if len(set(response.phrase_ids)) != len(response.phrase_ids):
        return False, "validator"
    if not set(response.phrase_ids).issubset(ALLOWED_PHRASE_IDS):
        return False, "validator"
    return True, "accepted"


def _set_reason(telemetry: dict | None, reason: str) -> None:
    if telemetry is not None:
        telemetry["fallback_reason"] = reason


def generate_note(findings, metrics: Metrics, urgency: Urgency, settings, telemetry: dict | None = None) -> Note:
    """Call the optional local SLM only as a bounded gate, never as a prose writer."""
    template = build_template_note(findings, metrics, urgency)
    if not settings.slm_enabled:
        _set_reason(telemetry, "disabled")
        return template
    if settings.offline is True:
        _set_reason(telemetry, "offline")
        return template
    # No metrics, findings, urgency, or free-form output are sent/accepted.
    prompt = {
        "allowed_phrase_ids": sorted(ALLOWED_PHRASE_IDS),
        "instructions": "Return JSON only: {\"phrase_ids\":[...]} using one or more allowed IDs. No prose, numbers, findings, urgency, diagnosis, or medical claims.",
    }
    try:
        request = urllib.request.Request(
            f"{settings.ollama_host.rstrip('/')}/api/generate",
            data=json.dumps({"model": settings.slm_model, "prompt": json.dumps(prompt), "format": "json", "stream": False}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=getattr(settings, "slm_timeout_seconds", 5.0)) as response:
            try:
                outer = json.loads(response.read())
                payload = json.loads(outer["response"])
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                _set_reason(telemetry, "bad_json")
                return template
        accepted, reason = validate_phrase_payload(payload)
        if not accepted:
            _set_reason(telemetry, reason)
            return template
        # Deliberately return the code/template note, not model-generated prose.
        _set_reason(telemetry, "accepted_bounded_gate")
        return template
    except TimeoutError:
        _set_reason(telemetry, "timeout")
    except urllib.error.HTTPError as exc:
        _set_reason(telemetry, f"http_error_{exc.code}")
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            _set_reason(telemetry, "timeout")
        else:
            _set_reason(telemetry, "connection")
    except (ConnectionError, socket.timeout, OSError):
        _set_reason(telemetry, "connection")
    except Exception:
        _set_reason(telemetry, "validator")
    return template
