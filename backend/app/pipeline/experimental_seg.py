from functools import lru_cache
import numpy as np
from ..modules.ct_ich_seg import CTICHSegModule


@lru_cache(maxsize=2)
def segmentation_model(models_dir):
    return CTICHSegModule(models_dir)


def segment_volume(volume, models_dir):
    if volume.modality != "CT" or volume.source != "dicom":
        return None

    model = segmentation_model(models_dir)

    if not model.available():
        return None

    array = np.asarray(volume.array, dtype=np.float32)

    if array.ndim != 3 or not np.isfinite(array).all():
        return None

    masks = []

    for start in range(0, len(array), 4):
        batch = array[start:start + 4]
        result = model.predict(
            batch,
            native_size=tuple(array.shape[1:])
        )

        logits = np.asarray(result["mask_logits"])
        if not np.isfinite(logits).all():
            raise ValueError("Non-finite segmentation output")

        masks.append(np.asarray(result["mask"], dtype=bool)[:, 0])

    mask = np.concatenate(masks, axis=0)

    if mask.shape != array.shape:
        raise ValueError("Segmentation shape mismatch")

    return mask
