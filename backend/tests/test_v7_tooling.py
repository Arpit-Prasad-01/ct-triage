import json
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location

import numpy as np
from PIL import Image


def load_script(name):
    spec = spec_from_file_location(name, Path(__file__).resolve().parents[1] / "scripts" / f"{name}.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_multidisease_training_jpg_is_three_channel_normalized(tmp_path):
    script = load_script("compare_multidisease_preprocessing")
    image_path = tmp_path / "sanitized.jpg"
    Image.fromarray(np.full((8, 10), 128, dtype=np.uint8)).save(image_path)
    result = script.training_jpg(image_path)
    assert result.shape == (3, 224, 224)
    assert result.dtype == np.float32
    assert np.isfinite(result).all()


def test_midline_descriptor_reports_types_without_values():
    script = load_script("describe_midline_labels")
    result = script._describe_rows([{"label": True, "study": "redacted"}, {"label": 0}])
    rendered = json.dumps(result)
    assert result["label_schema"].startswith("UNKNOWN")
    assert result["row_count"] == 2
    assert "redacted" not in rendered
    assert "row_values_output" not in result
