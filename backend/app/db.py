"""Local privacy-safe case storage.

Only structured analysis output and derived pixel PNGs are persisted. Patient
identifiers and source DICOM metadata are deliberately never written.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .config import get_settings
from .auth import owner
from .errors import PipelineError


def _root() -> Path:
    root = get_settings().data_dir / "cases"
    if owner.get():
        root = get_settings().data_dir / "accounts" / owner.get() / "cases"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _case_dir(case_id: str) -> Path:
    if not case_id or case_id in {".", ".."} or "/" in case_id or "\\" in case_id:
        raise PipelineError("BAD_REQUEST", "Invalid case id")
    return _root() / case_id


def _result_path(case_id: str) -> Path:
    return _case_dir(case_id) / "result.json"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    temporary.replace(path)


def save_case(result: dict[str, Any], slices: np.ndarray | None = None, ct_windows: bool = False) -> None:
    case_id = str(result.get("case_id", ""))
    directory = _case_dir(case_id)
    directory.mkdir(parents=True, exist_ok=True)
    # result is already built from privacy-filtered schemas; do not add upload metadata.
    _write_json(directory / "result.json", result)
    if slices is None:
        return
    slice_dir = directory / "slices"
    slice_dir.mkdir(exist_ok=True)
    array = np.asarray(slices)
    if array.ndim != 3:
        return
    for index, pixels in enumerate(array):
        data = np.asarray(pixels, dtype=np.float32)
        low, high = float(np.nanmin(data)), float(np.nanmax(data))
        scaled = np.zeros(data.shape, dtype=np.uint8) if high <= low else np.clip((data - low) / (high - low) * 255, 0, 255).astype(np.uint8)
        Image.fromarray(scaled, mode="L").save(slice_dir / f"{index}.png", format="PNG")
        if ct_windows:
            from .pipeline.preprocess import WINDOWS, apply_window
            for name, params in WINDOWS.items():
                target = directory / "windows" / name
                target.mkdir(parents=True, exist_ok=True)
                gray = (apply_window(data, *params) * 255).astype(np.uint8)
                Image.fromarray(gray, mode="L").save(target / f"{index}.png")


def get_case(case_id: str) -> dict[str, Any]:
    path = _result_path(case_id)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PipelineError("NOT_FOUND", f"Case not found: {case_id}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise PipelineError("CORRUPT_FILE", f"Case data could not be read: {case_id}") from exc


def list_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in _root().glob("*/result.json"):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
            cases.append(item)
        except (OSError, json.JSONDecodeError):
            continue
    urgency_order = {"CRITICAL": 0, "URGENT": 1, "ROUTINE": 2, "NORMAL": 3}
    return sorted(cases, key=lambda item: (urgency_order.get(item.get("urgency", {}).get("level", ""), 4), item.get("created_at", "")), reverse=False)


def slice_path(case_id: str, index: int, window: str = "raw") -> Path:
    if index < 0:
        raise PipelineError("NOT_FOUND", "Slice not found")
    directory = _case_dir(case_id)
    if window not in {"raw", "brain", "bone", "subdural"}:
        raise PipelineError("BAD_REQUEST", "Invalid window")
    path = directory / "slices" / f"{index}.png" if window == "raw" else directory / "windows" / window / f"{index}.png"
    if not path.is_file():
        raise PipelineError("NOT_FOUND", f"Slice not found: {index}")
    return path


def overlay_path(case_id: str, finding_id: str, index: int) -> Path:
    result = get_case(case_id)
    finding = next((item for item in result.get("findings", []) if item.get("id") == finding_id), None)
    if not finding or finding.get("has_overlay") is not True:
        raise PipelineError("NOT_FOUND", "No real overlay is available for this finding")
    path = _case_dir(case_id) / "overlays" / finding_id / f"{index}.png"
    if not path.is_file():
        raise PipelineError("NOT_FOUND", "No real overlay is available for this slice")
    return path


def delete_case(case_id: str) -> None:
    directory = _case_dir(case_id)
    if not directory.is_dir():
        raise PipelineError("NOT_FOUND", f"Case not found: {case_id}")
    shutil.rmtree(directory)


def save_experimental_mask(case_id, mask):
    directory = _case_dir(case_id) / "experimental_masks"
    directory.mkdir(parents=True, exist_ok=True)

    for index, pixels in enumerate(mask):
        pixels = np.asarray(pixels, dtype=bool)
        rgba = np.zeros((*pixels.shape, 4), dtype=np.uint8)
        rgba[pixels] = [255, 40, 40, 120]

        Image.fromarray(rgba, mode="RGBA").save(
            directory / f"{index}.png"
        )


def experimental_mask_path(case_id, index):
    get_case(case_id)

    if index < 0:
        raise PipelineError("NOT_FOUND", "Mask unavailable")

    path = _case_dir(case_id) / "experimental_masks" / f"{index}.png"

    if not path.is_file():
        raise PipelineError("NOT_FOUND", "Mask unavailable")

    return path
