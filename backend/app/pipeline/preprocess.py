"""Preprocessing shared by the ONNX modules."""
from __future__ import annotations

import numpy as np
from PIL import Image

from .dicom_io import Volume

IMG_SIZE = 224
MEAN = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
STD = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
WINDOWS = {"brain": (80.0, 40.0), "subdural": (200.0, 80.0), "bone": (2800.0, 600.0)}


def apply_window(hu: np.ndarray, width: float, level: float) -> np.ndarray:
    low, high = level - width / 2.0, level + width / 2.0
    return np.clip((hu - low) / (high - low), 0.0, 1.0).astype(np.float32)


def _resize(channels: np.ndarray) -> np.ndarray:
    resized = []
    for channel in channels:
        image = Image.fromarray(np.clip(channel * 255.0, 0, 255).astype(np.uint8), mode="L")
        image = image.resize((IMG_SIZE, IMG_SIZE), Image.Resampling.BILINEAR)
        resized.append(np.asarray(image, dtype=np.float32) / 255.0)
    return np.stack(resized)


def _normalise(channels: np.ndarray) -> np.ndarray:
    return (channels - MEAN) / STD


def preprocess_volume(volume: Volume, model_group: str | None = None) -> tuple[np.ndarray, list[str]]:
    """Return model input with shape ``(Z, 3, 224, 224)`` and warnings."""
    warnings: list[str] = []
    output = []
    for slice_array in volume.array.astype(np.float32):
        if volume.modality.upper() == "CT":
            if model_group == "ct_multidisease":
                gray = np.clip(slice_array / 255.0, 0.0, 1.0)
                warnings.append("ct_multidisease preprocessing uses grayscale/255 trained on JPG; DICOM window is not verified")
                channels = np.stack([gray, gray, gray])
            else:
                channels = np.stack([apply_window(slice_array, *WINDOWS[name]) for name in ("brain", "subdural", "bone")])
        else:
            low, high = np.percentile(slice_array, [1, 99])
            if high <= low:
                scaled = np.zeros_like(slice_array, dtype=np.float32)
            else:
                scaled = np.clip((slice_array - low) / (high - low), 0.0, 1.0)
            channels = np.stack([scaled, scaled, scaled])
        output.append(_normalise(_resize(channels)))
    return np.stack(output).astype(np.float32), sorted(set(warnings))
