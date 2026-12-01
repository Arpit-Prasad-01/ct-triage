"""Public P2 entry point: upload -> structured AnalysisResult."""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ..config import get_settings
from ..schemas import AnalysisResult, Disclaimer, Latency, Metrics, Series
from .aspects import estimate_aspects
from .input_guard import guard_inputs
from .metrics import mask_metrics
from .midline import estimate_midline_shift
from .slm import generate_note
from .urgency import evaluate_urgency
from ..modules.registry import build_registry


def _materialise_files(files):
    if isinstance(files, (str, Path, bytes, bytearray)) or hasattr(files, "read"):
        return [files]
    return list(files)


def _disclaimer(settings):
    try:
        data = json.loads(settings.disclaimer_path.read_text(encoding="utf-8"))
        return Disclaimer(en=data["en"], hi=data["hi"])
    except (OSError, ValueError, KeyError):
        return Disclaimer(
            en="Research prototype for decision support only. Treating physician must confirm all findings.",
            hi="यह निर्णय-सहायता के लिए शोध प्रोटोटाइप है। डॉक्टर सभी निष्कर्षों की पुष्टि करें।",
        )


def analyze(files, modality: str = "auto") -> AnalysisResult:
    settings = get_settings()
    started = time.perf_counter()
    volume = guard_inputs(_materialise_files(files), modality, settings)
    guard_ms = (time.perf_counter() - started) * 1000
    modules = build_registry(settings.models_dir, settings.agg)
    findings = []
    warnings = []
    inference_start = time.perf_counter()
    for name, module in modules.items():
        if not module.available():
            warnings.append(f"{name}: module not available; no prediction was generated for this upload")
            continue
        module_findings = module.predict(volume)
        for finding in module_findings:
            if not any(existing.id == finding.id for existing in findings):
                findings.append(finding)
    inference_ms = (time.perf_counter() - inference_start) * 1000
    warnings.extend("ct_multidisease: DICOM window is not verified" for _ in [0] if volume.modality == "CT" and modules["ct_multidisease"].available())

    metrics_start = time.perf_counter()
    metrics_data = mask_metrics(None, volume.spacing_mm, findings)
    midline = estimate_midline_shift(volume.array, volume.spacing_mm, settings.midline_threshold_mm) if volume.modality == "CT" else {"flag": None, "mm": None}
    metrics_data["midline_shift_flag"] = midline["flag"]
    metrics_data["midline_shift_mm_estimate"] = midline["mm"]
    metrics_data["aspects_estimate"] = estimate_aspects(volume).model_dump()
    metrics = Metrics(**metrics_data)
    metrics_ms = (time.perf_counter() - metrics_start) * 1000
    urgency = evaluate_urgency(findings, metrics, settings.urgency_path, warnings)
    note_start = time.perf_counter()
    note = generate_note(findings, metrics, urgency, settings)
    note_ms = (time.perf_counter() - note_start) * 1000
    total_ms = (time.perf_counter() - started) * 1000
    return AnalysisResult(
        case_id=f"c_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}",
        modality=volume.modality,
        series=Series(num_slices=int(volume.array.shape[0]), spacing_mm=list(volume.spacing_mm), source=volume.source),
        findings=findings,
        metrics=metrics,
        urgency=urgency,
        note=note,
        model_versions={name: module.version() for name, module in modules.items()},
        latency_ms=Latency(preprocess=guard_ms, inference=inference_ms, metrics=metrics_ms, note=note_ms, total=total_ms),
        demo_mode=False,
        disclaimer=_disclaimer(settings),
        created_at=datetime.now(timezone.utc).isoformat(),
        warnings=warnings,
    )
