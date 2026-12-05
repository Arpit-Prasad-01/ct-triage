"""Readers for the upload formats accepted by the P2 pipeline.

The reader keeps only technical, non-identifying metadata. Pixel data is never
logged and patient identifiers are deliberately not copied into ``Volume.meta``.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO, Iterable

import numpy as np
from PIL import Image

from ..errors import PipelineError


@dataclass
class Volume:
    modality: str
    array: np.ndarray
    spacing_mm: tuple[float | None, float | None, float | None]
    source: str
    meta: dict = field(default_factory=dict)


_PRIVATE_TAGS = {
    "PatientName", "PatientID", "PatientBirthDate", "PatientSex", "PatientAge",
    "OtherPatientIDs", "OtherPatientNames", "AccessionNumber", "ReferringPhysicianName",
    "InstitutionName", "StudyID", "SeriesNumber",
}


def _as_bytes(item: object) -> tuple[str, bytes]:
    if isinstance(item, (str, Path)):
        path = Path(item)
        try:
            return path.name, path.read_bytes()
        except OSError as exc:
            raise PipelineError("CORRUPT_FILE", f"Could not read input file: {path.name}") from exc
    if isinstance(item, (bytes, bytearray)):
        return "upload", bytes(item)
    if hasattr(item, "read"):
        name = getattr(item, "name", "upload")
        try:
            if hasattr(item, "seek"):
                item.seek(0)
            return Path(str(name)).name, item.read()
        except OSError as exc:
            raise PipelineError("CORRUPT_FILE", "Could not read uploaded file") from exc
    raise PipelineError("CORRUPT_FILE", "Unsupported upload object")


def _dicom_meta(ds) -> dict:
    result = {}
    for key in ("Modality", "BodyPartExamined", "SeriesDescription", "StudyDescription"):
        value = getattr(ds, key, None)
        if value not in (None, ""):
            result[key] = str(value)
    return result


def _slice_key(ds, index: int) -> tuple[int, float, int]:
    position = getattr(ds, "ImagePositionPatient", None)
    if position is not None and len(position) >= 3:
        return (0, float(position[2]), index)
    return (1, float(getattr(ds, "InstanceNumber", index)), index)


def _read_dicom_bytes(items: list[tuple[str, bytes]]) -> Volume:
    import pydicom

    datasets = []
    for name, raw in items:
        try:
            ds = pydicom.dcmread(io.BytesIO(raw), force=False)
            if hasattr(ds, "PixelData"):
                datasets.append(ds)
        except Exception as exc:  # pydicom has several decode exception types
            raise PipelineError("CORRUPT_FILE", f"Could not decode DICOM file: {name}") from exc
    if not datasets:
        raise PipelineError("NOT_DICOM", "No readable DICOM image was found")

    datasets = [ds for _, ds in sorted(enumerate(datasets), key=lambda pair: _slice_key(pair[1], pair[0]))]
    first = datasets[0]
    try:
        pixels = []
        for ds in datasets:
            raw_pixels = ds.pixel_array.astype(np.float32)
            slope = float(getattr(ds, "RescaleSlope", 1.0))
            intercept = float(getattr(ds, "RescaleIntercept", 0.0))
            pixels.append(raw_pixels * slope + intercept)
        array = np.stack(pixels, axis=0).astype(np.float32)
    except Exception as exc:
        raise PipelineError("CORRUPT_FILE", "DICOM pixel data could not be decoded") from exc

    modality = str(getattr(first, "Modality", "")).upper()
    modality = "MRI" if modality in {"MR", "MRI"} else "CT" if modality == "CT" else modality
    if not modality:
        modality = "CT" if hasattr(first, "RescaleIntercept") else "MRI"
    pixel_spacing = getattr(first, "PixelSpacing", None)
    dy_dx = (float(pixel_spacing[0]), float(pixel_spacing[1])) if pixel_spacing is not None and len(pixel_spacing) >= 2 else (None, None)
    if len(datasets) > 1:
        positions = [getattr(ds, "ImagePositionPatient", None) for ds in datasets]
        if all(p is not None and len(p) >= 3 for p in positions):
            dz = float(np.median(np.abs(np.diff([float(p[2]) for p in positions]))))
        else:
            dz = float(getattr(first, "SpacingBetweenSlices", getattr(first, "SliceThickness", 1.0)))
    else:
        dz = float(getattr(first, "SliceThickness", 1.0)) if hasattr(first, "SliceThickness") else None
    spacing = (dz, dy_dx[0], dy_dx[1])
    return Volume(modality, array, spacing, "dicom", _dicom_meta(first))


def _read_image(name: str, raw: bytes) -> Volume:
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image = image.convert("L")
            array = np.asarray(image, dtype=np.float32)[None, ...]
    except Exception as exc:
        raise PipelineError("CORRUPT_FILE", f"Could not decode image: {name}") from exc
    return Volume("MRI", array, (None, None, None), "image", {"filename": name})


def _read_nifti(name: str, raw: bytes) -> Volume:
    try:
        import nibabel as nib
        image = nib.load(io.BytesIO(raw))
        array = np.asarray(image.get_fdata(dtype=np.float32))
        if array.ndim == 2:
            array = array[None, ...]
        elif array.ndim != 3:
            raise ValueError("NIfTI must be 2D or 3D")
        spacing = tuple(float(x) for x in image.header.get_zooms()[:3])
    except Exception as exc:
        raise PipelineError("CORRUPT_FILE", f"Could not decode NIfTI file: {name}") from exc
    return Volume("MRI", array.astype(np.float32), spacing, "nifti", {"filename": name})


def _sniff_name(name: str, raw: bytes) -> str:
    """Give a nameless upload (raw bytes) a file extension from its first bytes."""
    if name.lower().endswith((".dcm", ".png", ".jpg", ".jpeg", ".bmp", ".nii", ".nii.gz", ".zip")):
        return name
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return name + ".png"
    if raw[:3] == b"\xff\xd8\xff":
        return name + ".jpg"
    if raw[:2] == b"\x1f\x8b":
        return name + ".nii.gz"
    return name


def _expand_items(items: Iterable[object]) -> list[tuple[str, bytes]]:
    expanded = []
    for item in items:
        name, raw = _as_bytes(item)
        if name.lower().endswith(".zip") or raw[:4] == b"PK\x03\x04":
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                    for info in archive.infolist():
                        if info.is_dir() or Path(info.filename).is_absolute() or ".." in Path(info.filename).parts:
                            raise PipelineError("CORRUPT_FILE", "ZIP contains an unsafe path")
                        if info.file_size > 500 * 1024 * 1024:
                            raise PipelineError("TOO_LARGE", "ZIP member is too large")
                        expanded.append((Path(info.filename).name, archive.read(info)))
            except PipelineError:
                raise
            except Exception as exc:
                raise PipelineError("CORRUPT_FILE", f"Could not read ZIP: {name}") from exc
        else:
            expanded.append((_sniff_name(name, raw), raw))
    return expanded


def read_inputs(files: Iterable[object]) -> Volume:
    """Read one upload or a series into the contract's internal Volume."""
    items = _expand_items(files)
    if not items:
        raise PipelineError("CORRUPT_FILE", "No input files were supplied")
    lower_names = [name.lower() for name, _ in items]
    if any(name.endswith(".nii") or name.endswith(".nii.gz") for name in lower_names):
        return _read_nifti(*next(item for item in items if item[0].lower().endswith((".nii", ".nii.gz"))))
    image_exts = (".png", ".jpg", ".jpeg", ".bmp")
    if all(name.endswith(image_exts) for name in lower_names):
        if len(items) == 1:
            return _read_image(*items[0])
        arrays = [_read_image(*item).array[0] for item in items]
        return Volume("MRI", np.stack(arrays).astype(np.float32), (None, None, None), "image", {})
    return _read_dicom_bytes(items)
