import json
import socket
import urllib.error
from types import SimpleNamespace

import pytest

from app.pipeline.slm import generate_note, validate_phrase_payload
from app.schemas import Metrics, Urgency


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return json.dumps({"response": json.dumps(self.payload)}).encode()


def settings(**kwargs):
    base = dict(slm_enabled=True, offline=False, ollama_host="http://local", slm_model="dummy", slm_timeout_seconds=1.25)
    base.update(kwargs)
    return SimpleNamespace(**base)


def args():
    return [], Metrics(estimated_volume_cm3=2.5), Urgency(level="routine", label_en="routine", label_hi="routine")


def test_bounded_response_is_accepted_but_note_is_template(monkeypatch):
    seen = {}

    def fake(req, timeout):
        seen["timeout"] = timeout
        seen["body"] = json.loads(req.data)
        return FakeResponse({"phrase_ids": ["acknowledge_review", "include_metrics"]})

    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", fake)
    telemetry = {}
    note = generate_note(*args(), settings(), telemetry)
    assert note.generator == "template"
    assert seen["timeout"] == 1.25
    prompt = json.loads(seen["body"]["prompt"])
    assert "allowed_phrase_ids" in prompt
    assert "findings" not in prompt and "urgency" not in prompt and "metrics" not in prompt
    assert telemetry["fallback_reason"] == "accepted_bounded_gate"


@pytest.mark.parametrize("text", [
    "FDA approved, confirmed bleed",
    "Large epidural hemorrhage, operate now",
    "No bleeding. No review needed.",
    "diagnoses",
    "Diagnostic of bleed",
    "निदान... चिकित्सकीय रूप से प्रमाणित",
    "Shift twelve mm",
    "volume/probability swap",
    "   ",
])
def test_all_free_form_or_claim_examples_are_rejected(text):
    assert validate_phrase_payload({"en": text, "hi": text, "whatsapp": text}) == (False, "schema")


def test_unknown_and_duplicate_phrase_ids_are_rejected():
    assert validate_phrase_payload({"phrase_ids": ["invented_claim"]}) == (False, "schema")
    assert validate_phrase_payload({"phrase_ids": ["include_metrics", "include_metrics"]}) == (False, "validator")


def test_bad_json_and_schema_reasons(monkeypatch):
    telemetry = {}
    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", lambda *a, **k: FakeResponse({"not_phrase_ids": []}))
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "schema"

    class BadResponse(FakeResponse):
        def read(self):
            return b"not-json"

    telemetry = {}
    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", lambda *a, **k: BadResponse({}))
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "bad_json"


def test_timeout_and_connection_reasons(monkeypatch):
    def timeout(*args, **kwargs):
        raise TimeoutError("simulated")

    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", timeout)
    telemetry = {}
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "timeout"

    def connection(*args, **kwargs):
        raise ConnectionError("simulated")

    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", connection)
    telemetry = {}
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "connection"

    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError(socket.timeout("simulated"))))
    telemetry = {}
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "timeout"


def test_http_error_reason_includes_status_code(monkeypatch):
    error = urllib.error.HTTPError("http://local", 503, "service unavailable", {}, None)
    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(error))
    telemetry = {}
    generate_note(*args(), settings(), telemetry)
    assert telemetry["fallback_reason"] == "http_error_503"


def test_offline_never_calls_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("network called")

    monkeypatch.setattr("app.pipeline.slm.urllib.request.urlopen", forbidden)
    telemetry = {}
    note = generate_note(*args(), settings(offline=True), telemetry)
    assert note.generator == "template"
    assert telemetry["fallback_reason"] == "offline"
