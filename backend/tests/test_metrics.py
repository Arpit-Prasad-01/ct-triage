import numpy as np

from app.pipeline.metrics import mask_metrics
from app.schemas import Finding, Metrics


def test_known_cube_volume_and_slice_range():
    mask = np.zeros((5, 4, 4), dtype=bool)
    mask[1:3, 1:3, 1:3] = True  # 8 voxels, 2*2*2 mm = 0.064 cm3
    result = mask_metrics(mask, (2, 2, 2), [])
    assert result["estimated_volume_cm3"] == 0.064
    assert result["slice_range"] == [1, 2]


def test_missing_spacing_never_guesses_volume():
    mask = np.ones((2, 2, 2), dtype=bool)
    result = mask_metrics(mask, (None, 1, 1), [])
    assert result["estimated_volume_cm3"] is None
    assert result["slice_range"] is None


def test_subtype_probabilities_and_schema_shape():
    findings = [Finding(id="ct_ich_epidural", name_en="epidural", name_hi="h", modality="CT", compartment="x", probability=0.8, positive=True, status="screening"), Finding(id="ct_ich_subdural", name_en="subdural", name_hi="h", modality="CT", compartment="x", probability=0.7, positive=True, status="screening")]
    result = mask_metrics(None, (1, 1, 1), findings)
    assert result["subtypes"] == ["epidural", "subdural"]
    assert result["estimated_volume_cm3"] is None


def test_metrics_json_schema_contains_contract_fields():
    schema = Metrics.model_json_schema()
    props = schema["properties"]
    assert {"hemorrhage_detected", "subtypes", "subtype_probabilities", "estimated_volume_cm3", "aspects_estimate"} <= set(props)
