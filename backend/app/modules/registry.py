from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from .ct_ich_cls import CTICHModule
from .ct_multidisease import CTMultidiseaseModule
from .mri_tumor import MRITumorModule


@lru_cache(maxsize=4)
def _cached_modules(models_dir: Path, agg: str) -> tuple:
    # Reuse module objects so ONNX sessions load once. Restart after replacing a model file.
    return (
        CTICHModule(models_dir, agg="max"),
        CTMultidiseaseModule(models_dir, agg=agg),
        MRITumorModule(models_dir, agg=agg),
    )


def build_registry(models_dir: Path, agg: str = "topk_mean") -> dict:
    modules = _cached_modules(Path(models_dir).resolve(), agg)
    return {module.model_group: module for module in modules}


def model_summary(models_dir: Path, agg: str = "topk_mean") -> dict:
    modules = build_registry(models_dir, agg)
    return {
        name: {"available": module.available(), "version": module.version()}
        for name, module in modules.items()
    }
