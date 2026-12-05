from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response

from ..config import get_settings
from ..db import delete_case, get_case, list_cases, overlay_path, save_case, slice_path
from ..errors import PipelineError

router = APIRouter()

_DEMO_CASES = {
    "ct_subdural",
    "ct_midline",
    "ct_normal",
    "ct_multi",
    "mri_tumor",
    "ct_subdural_prior1",
    "ct_subdural_prior2",
}


def _shared_path(name: str) -> Path:
    return get_settings().shared_dir / name


def _runtime():
    from ..pipeline.orchestrator import analyze
    from ..modules.registry import model_summary

    return analyze, model_summary


def _model_summary(settings):
    _, model_summary = _runtime()
    return model_summary(settings.models_dir, settings.agg)


def _run_analysis(files, modality: str):
    run_analysis, _ = _runtime()
    return run_analysis(files, modality=modality)


def _demo_path(case: str) -> Path:
    if case not in _DEMO_CASES:
        raise PipelineError("NOT_FOUND", f"Unknown demo case: {case}")
    path = _shared_path("mock") / f"{case}.json"
    if not path.is_file():
        raise PipelineError("NOT_FOUND", f"Demo case is unavailable: {case}")
    return path


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "demo_mode": settings.demo_mode,
        "models": _model_summary(settings),
    }


@router.get("/findings")
def findings() -> dict:
    settings = get_settings()
    try:
        registry = json.loads(settings.registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PipelineError("CORRUPT_FILE", "Findings registry could not be read") from exc
    return {"registry": registry, "models": _model_summary(settings)}


@router.post("/analyze")
async def analyze(
    files: list[UploadFile] = File(...),
    modality: str = Query("auto"),
    lang: str = Query("en"),
) -> dict:
    if lang not in {"en", "hi"}:
        raise PipelineError("BAD_REQUEST", "lang must be en or hi")
    if not files:
        raise PipelineError("BAD_REQUEST", "At least one file is required")
    payloads: list[bytes] = []
    try:
        for upload in files:
            payloads.append(await upload.read())
    finally:
        for upload in files:
            await upload.close()
    result = _run_analysis(payloads, modality=modality)
    payload = result.to_json_dict()
    # Persist only the privacy-filtered result and derived pixel slices. The
    # source upload and DICOM identifiers are never written to DATA_DIR.
    try:
        from ..pipeline.dicom_io import read_inputs

        volume = read_inputs(payloads)
        save_case(payload, volume.array, ct_windows=(volume.modality == "CT" and volume.source == "dicom"))

        if volume.modality == "CT" and volume.source == "dicom":
            from ..pipeline.experimental_seg import segment_volume
            from ..db import save_experimental_mask

            try:
                mask = segment_volume(volume, get_settings().models_dir)

                if mask is not None:
                    save_experimental_mask(payload["case_id"], mask)

                    payload["warnings"].append(
                        "Experimental segmentation available. "
                        "Test Dice 0.4928; spatial alignment not independently verified. "
                        "An empty mask does not exclude hemorrhage. "
                        "Not used for urgency or diagnosis."
                    )

                    payload["model_versions"]["ct_ich_seg"] = "0.1-experimental"
                    save_case(payload)
                else:
                    payload["warnings"].append(
                        "Experimental segmentation unavailable."
                    )
                    save_case(payload)

            except Exception:
                payload["warnings"].append(
                    "Experimental segmentation failed; no reliable mask available."
                )
                save_case(payload)

    except Exception:
        # Analysis remains usable if optional local slice materialisation fails.
        save_case(payload)
    return payload


@router.get("/cases")
def cases() -> dict:
    return {"cases": list_cases()}


@router.get("/cases/{case_id}")
def case_detail(case_id: str) -> dict:
    return get_case(case_id)



@router.get("/cases/{case_id}/report.pdf")
def case_report(case_id: str) -> Response:
    from ..report_pdf import generate_report

    payload = get_case(case_id)
    return Response(
        content=generate_report(payload),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=ct-triage-report.pdf",
            "Cache-Control": "no-store",
        },
    )


@router.get("/cases/{case_id}/slices/{index}")
def case_slice(case_id: str, index: int, window: str = Query("raw")) -> FileResponse:
    if window not in {"brain", "subdural", "bone", "raw"}:
        raise PipelineError("BAD_REQUEST", "window must be brain, subdural, bone, or raw")
    # Windowing is performed by the pipeline before persistence. Until the
    # pipeline exposes per-window derived pixels, all stored slices are the
    # privacy-safe normalised source slice; no synthetic overlay is created.
    return FileResponse(slice_path(case_id, index, window), media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/cases/{case_id}/overlay/{finding_id}/{index}")
def case_overlay(case_id: str, finding_id: str, index: int) -> FileResponse:
    return FileResponse(overlay_path(case_id, finding_id, index), media_type="image/png")


@router.get("/cases/{case_id}/experimental-mask/{index}")
def case_experimental_mask(case_id: str, index: int):
    from ..db import experimental_mask_path
    return FileResponse(
        experimental_mask_path(case_id, index),
        media_type="image/png",
        headers={"Cache-Control": "no-store"}
    )


@router.delete("/cases/{case_id}", status_code=204)
def case_delete(case_id: str) -> None:
    delete_case(case_id)


@router.get("/demo/{case}")
@router.post("/demo/{case}")
def demo(case: str) -> dict:
    try:
        return json.loads(_demo_path(case).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PipelineError("CORRUPT_FILE", f"Demo fixture is invalid: {case}") from exc


async def pipeline_error_handler(_: Request, exc: PipelineError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())
