from io import BytesIO

import numpy as np
from PIL import Image

from app.demo.synthetic import CASES, synthetic_volume
from app.pipeline.orchestrator import analyze
from app.pipeline.slm import generate_note
from app.schemas import Metrics, Urgency


def image_upload(index):
    stream = BytesIO()
    Image.fromarray(np.full((32, 32), index % 255, dtype=np.uint8)).save(stream, format="PNG")
    stream.name = f"slice_{index}.png"
    return stream


def test_all_demo_cases_are_synthetic_and_have_no_patient_metadata():
    assert CASES == {"ct_subdural", "ct_midline", "ct_normal", "ct_multi", "mri_tumor"}
    for case in CASES:
        volume = synthetic_volume(case)
        assert volume.source == "demo"
        assert "PatientName" not in volume.meta
        assert "PatientID" not in volume.meta


def test_offline_slm_does_not_attempt_network(monkeypatch):
    def fail_network(*_args, **_kwargs):
        raise AssertionError("network call in offline mode")
    monkeypatch.setattr("urllib.request.urlopen", fail_network)
    settings = type("Settings", (), {"slm_enabled": True, "offline": True, "ollama_host": "http://127.0.0.1", "slm_model": "dummy"})()
    note = generate_note([], Metrics(), Urgency(level="NORMAL", label_en="", label_hi=""), settings)
    assert note.generator == "template"


def test_full_pipeline_smoke_for_30_and_200_mri_slices(monkeypatch, tmp_path):
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    for count in (30, 200):
        result = analyze([image_upload(i) for i in range(count)], modality="MRI")
        assert result.series.num_slices == count
        assert result.latency_ms.total >= 0
