from io import BytesIO

import numpy as np
from PIL import Image

from app.pipeline.orchestrator import analyze


def image_upload():
    stream = BytesIO()
    Image.fromarray(np.full((32, 32), 100, dtype=np.uint8)).save(stream, format="PNG")
    stream.name = "brain.png"
    return stream


def test_analyze_real_upload_does_not_fabricate_missing_models(monkeypatch, tmp_path):
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    result = analyze([image_upload()], modality="MRI")
    assert result.modality == "MRI"
    assert result.series.num_slices == 1
    assert result.findings == []
    assert result.urgency.level == "NORMAL"
    assert "not a clearance" in result.urgency.label_en
    assert result.demo_mode is False
    assert result.disclaimer.en
    assert result.latency_ms.total >= 0
    assert any("module not available" in warning for warning in result.warnings)
