from io import BytesIO

import pytest

from app.errors import PipelineError
from app.pipeline.dicom_io import Volume
from app.pipeline.input_guard import guard_volume


def volume(modality="CT", slices=5, meta=None):
    import numpy as np
    return Volume(modality, np.zeros((slices, 8, 8), dtype=np.float32), (1, 1, 1), "dicom", meta or {"BodyPartExamined": "HEAD"})


def test_guard_rejects_wrong_requested_modality():
    with pytest.raises(PipelineError, match="requested MRI") as error:
        guard_volume(volume(), modality="MRI")
    assert error.value.code == "UNSUPPORTED_MODALITY"


def test_guard_rejects_chest_series():
    with pytest.raises(PipelineError) as error:
        guard_volume(volume(meta={"BodyPartExamined": "CHEST"}))
    assert error.value.code == "NOT_HEAD"


def test_guard_rejects_short_ct_series():
    with pytest.raises(PipelineError) as error:
        guard_volume(volume(slices=4))
    assert error.value.code == "TOO_FEW_SLICES"


def test_guard_accepts_head_ct_and_single_slice_mri():
    assert guard_volume(volume(), "CT").modality == "CT"
    mri = Volume("MRI", volume(slices=1).array, (None, None, None), "image", {})
    assert guard_volume(mri, "MRI").modality == "MRI"
