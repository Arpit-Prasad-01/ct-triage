import numpy as np

from app.pipeline.dicom_io import Volume
from app.pipeline.preprocess import apply_window, preprocess_volume


def test_ct_window_values_follow_width_and_level():
    hu = np.asarray([-1_000, 0, 40, 80, 1_000], dtype=np.float32)
    result = apply_window(hu, 80, 40)
    np.testing.assert_allclose(result, [0, 0, 0.5, 1, 1])


def test_ct_preprocessing_has_expected_model_shape():
    array = np.linspace(-1000, 1000, 2 * 8 * 8, dtype=np.float32).reshape(2, 8, 8)
    tensor, warnings = preprocess_volume(Volume("CT", array, (1, 1, 1), "demo"), "ct_ich_cls")
    assert tensor.shape == (2, 3, 224, 224)
    assert tensor.dtype == np.float32
    assert warnings == []


def test_mri_percentile_normalisation_replicates_grayscale():
    array = np.arange(25, dtype=np.float32).reshape(1, 5, 5)
    tensor, warnings = preprocess_volume(Volume("MRI", array, (None, None, None), "image"), "mri_tumor")
    assert tensor.shape == (1, 3, 224, 224)
    means = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
    stds = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)
    restored = tensor[0] * stds[:, None, None] + means[:, None, None]
    np.testing.assert_allclose(restored[0], restored[1], atol=1e-6)
    np.testing.assert_allclose(restored[1], restored[2], atol=1e-6)
    assert warnings == []


def test_multidisease_emits_unverified_dicom_window_warning():
    volume = Volume("CT", np.ones((1, 4, 4), dtype=np.float32), (1, 1, 1), "dicom")
    _, warnings = preprocess_volume(volume, "ct_multidisease")
    assert len(warnings) == 1
    assert "not verified" in warnings[0]
