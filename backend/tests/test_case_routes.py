from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.db import save_case
from app.auth import signer, COOKIE, owner
import hashlib



client = TestClient(app)


def result(case_id: str = "c_test_case") -> dict:
    return {
        "case_id": case_id,
        "modality": "CT",
        "series": {"num_slices": 1, "spacing_mm": [1.0, 1.0, 1.0], "source": "image"},
        "findings": [{
            "id": "ct_ich_any", "name_en": "Intracranial hemorrhage", "name_hi": "रक्तस्राव",
            "modality": "CT", "compartment": "parenchyma", "probability": 0.5,
            "positive": False, "status": "screening", "demo": False, "has_overlay": False,
            "details": {"slice_range": None, "class": None, "extra": {}},
        }],
        "metrics": {"estimated_volume_cm3": None},
        "urgency": {"level": "NORMAL", "label_en": "Normal", "label_hi": "सामान्य"},
        "note": {"en": "note", "hi": "नोट", "whatsapp": "note", "generator": "template", "schema_valid": True},
        "model_versions": {}, "latency_ms": {}, "demo_mode": False,
        "disclaimer": {"en": "Research prototype.", "hi": "शोध प्रोटोटाइप।"},
        "created_at": "2026-12-04T00:00:00+00:00", "warnings": [],
    }


def test_case_routes_are_local_and_overlay_is_not_faked(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    profile = {
        "sub": "case-test-user",
        "name": "Test User",
        "picture": ""
    }
    client.cookies.set(COOKIE, signer.dumps(profile))
    token = owner.set(hashlib.sha256(profile["sub"].encode()).hexdigest())
    try:
        save_case(
            result(),
            np.arange(16, dtype=np.float32).reshape(1, 4, 4)
        )
    finally:
        owner.reset(token)


    listed = client.get("/api/v1/cases")
    assert listed.status_code == 200
    assert listed.json()["cases"][0]["case_id"] == "c_test_case"

    detail = client.get("/api/v1/cases/c_test_case")
    assert detail.status_code == 200
    assert "PatientName" not in detail.text

    slice_response = client.get("/api/v1/cases/c_test_case/slices/0?window=raw")
    assert slice_response.status_code == 200
    assert slice_response.headers["content-type"] == "image/png"
    assert client.get("/api/v1/cases/c_test_case/slices/0?window=unknown").status_code == 400

    overlay = client.get("/api/v1/cases/c_test_case/overlay/ct_ich_any/0")
    assert overlay.status_code == 404
    assert overlay.json()["error"]["code"] == "NOT_FOUND"

    deleted = client.delete("/api/v1/cases/c_test_case")
    assert deleted.status_code == 204
    assert client.get("/api/v1/cases/c_test_case").json()["error"]["code"] == "NOT_FOUND"


def test_private_case_access_requires_login():
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/v1/cases").status_code == 401
        assert anonymous.get("/cases").status_code == 401


def test_accounts_are_isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    with TestClient(app) as a, TestClient(app) as b:
        a.cookies.set(COOKIE, signer.dumps({
            "sub": "account-a", "name": "A", "picture": ""
        }))
        b.cookies.set(COOKIE, signer.dumps({
            "sub": "account-b", "name": "B", "picture": ""
        }))

        token = owner.set(hashlib.sha256(b"account-a").hexdigest())
        try:
            save_case(result("c_private"))
        finally:
            owner.reset(token)

        assert a.get("/api/v1/cases/c_private").status_code == 200
        assert b.get("/api/v1/cases/c_private").status_code == 404
        assert b.delete("/api/v1/cases/c_private").status_code == 404
        assert b.get("/api/v1/cases").json()["cases"] == []
