import numpy as np

from app.pipeline.metrics import mask_metrics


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
