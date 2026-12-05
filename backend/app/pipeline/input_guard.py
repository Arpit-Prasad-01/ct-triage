"""Safety checks before preprocessing or model inference."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from ..config import Settings, get_settings
from ..errors import PipelineError
from .dicom_io import Volume, _as_bytes, _expand_items, read_inputs


_HEAD_WORDS = ("HEAD", "BRAIN", "SKULL", "CRANIUM", "NEURO")
_BODY_REJECTIONS = ("CHEST", "ABDOMEN", "ABDOMINAL", "PELVIS", "KNEE", "SPINE")


def _check_size(files: Iterable[object], settings: Settings) -> None:
    total = 0
    for item in files:
        _, raw = _as_bytes(item)
        total += len(raw)
    if total > settings.max_upload_mb * 1024 * 1024:
        raise PipelineError("TOO_LARGE", f"Upload exceeds {settings.max_upload_mb} MB limit")


def guard_volume(volume: Volume, modality: str = "auto", settings: Settings | None = None) -> Volume:
    """Validate a parsed volume and return it unchanged when it is acceptable."""
    settings = settings or get_settings()
    requested = modality.upper()
    actual = volume.modality.upper()
    if requested not in {"AUTO", "CT", "MRI", "MR"}:
        raise PipelineError("UNSUPPORTED_MODALITY", f"Unsupported modality: {modality}")
    if requested in {"CT", "MRI", "MR"} and actual != ("MRI" if requested == "MR" else requested):
        raise PipelineError("UNSUPPORTED_MODALITY", f"Input is {actual}, not requested {requested}")
    if actual not in {"CT", "MRI"}:
        raise PipelineError("UNSUPPORTED_MODALITY", "Only CT and MRI head images are supported")
    if volume.array.ndim != 3 or volume.array.size == 0:
        raise PipelineError("CORRUPT_FILE", "Image data is empty or has an invalid shape")
    if actual == "CT" and volume.array.shape[0] < settings.min_ct_slices:
        raise PipelineError("TOO_FEW_SLICES", f"CT series needs at least {settings.min_ct_slices} slices")
    text = " ".join(str(v).upper() for v in volume.meta.values())
    if any(word in text for word in _BODY_REJECTIONS) and not any(word in text for word in _HEAD_WORDS):
        raise PipelineError("NOT_HEAD", "The series metadata indicates a non-head body region")
    if volume.source == "dicom" and not any(word in text for word in _HEAD_WORDS):
        # Missing head tags are allowed: many anonymised DICOM exports omit them.
        if any(word in text for word in _BODY_REJECTIONS):
            raise PipelineError("NOT_HEAD", "DICOM metadata does not describe a head study")
    return volume


def guard_inputs(files: Iterable[object], modality: str = "auto", settings: Settings | None = None) -> Volume:
    settings = settings or get_settings()
    materialised = list(files)
    _check_size(materialised, settings)
    try:
        volume = read_inputs(materialised)
    except PipelineError:
        raise
    except Exception as exc:
        raise PipelineError("CORRUPT_FILE", "Input could not be read") from exc
    return guard_volume(volume, modality, settings)
