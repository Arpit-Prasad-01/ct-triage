from io import BytesIO
import json
import pytest
from app.auth import signer, COOKIE


import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


client = TestClient(app)

@pytest.fixture(autouse=True)
def authenticated_client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    client.cookies.set(COOKIE, signer.dumps({
        "sub": "api-test-user",
        "name": "Test User",
        "picture": ""
    }))
    yield
    client.cookies.clear()



def png_bytes(value: int = 80) -> bytes:
    stream = BytesIO()
    Image.fromarray(np.full((16, 16), value, dtype=np.uint8)).save(stream, format="PNG")
    return stream.getvalue()


def test_health_root_and_contract_aliases():
    for path in ("/health", "/api/v1/health"):
        response = client.get(path)
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "models" in body


def test_findings_serves_registry_and_model_summary():
    response = client.get("/api/v1/findings")
    assert response.status_code == 200
    body = response.json()
    assert body["registry"]["project"]
    assert "findings" in body["registry"]
    assert "ct_ich_any" in {item["id"] for item in body["registry"]["findings"]}
    assert "models" in body


def test_demo_supports_get_post_and_root_alias():
    for method, path in (
        ("get", "/demo/ct_normal"),
        ("post", "/api/v1/demo/ct_normal"),
    ):
        response = getattr(client, method)(path)
        assert response.status_code == 200
        body = response.json()
        assert body["demo_mode"] is True
        assert all(item["demo"] is True for item in body["findings"])


def test_unknown_demo_returns_contract_error():
    response = client.get("/api/v1/demo/not-a-case")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_analyze_wrong_input_maps_to_corrupt_file():
    response = client.post(
        "/api/v1/analyze",
        files=[("files", ("bad.bin", b"not-an-image", "application/octet-stream"))],
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CORRUPT_FILE"


def test_analyze_tiny_synthetic_mri_matches_available_weights():
    response = client.post(
        "/analyze?modality=MRI",
        files=[("files", ("slice.png", png_bytes(), "image/png"))],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["modality"] == "MRI"
    assert body["series"]["source"] == "image"
    assert body["demo_mode"] is False
    if body["findings"]:
        assert all(item["id"].startswith("mri_") for item in body["findings"])
    else:
        assert any("module not available" in warning for warning in body["warnings"])
