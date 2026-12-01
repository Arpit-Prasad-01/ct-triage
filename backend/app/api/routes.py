from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, Query, Request, UploadFile
from fastapi.responses import JSONResponse

from ..config import get_settings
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
    return result.to_json_dict()


@router.get("/demo/{case}")
@router.post("/demo/{case}")
def demo(case: str) -> dict:
    try:
        return json.loads(_demo_path(case).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PipelineError("CORRUPT_FILE", f"Demo fixture is invalid: {case}") from exc


async def pipeline_error_handler(_: Request, exc: PipelineError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_dict())
