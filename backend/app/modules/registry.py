from __future__ import annotations

from pathlib import Path

from .ct_ich_cls import CTICHModule
from .ct_multidisease import CTMultidiseaseModule
from .mri_tumor import MRITumorModule


def build_registry(models_dir: Path, agg: str = "topk_mean") -> dict:
    modules = [
        CTICHModule(models_dir, agg="max"),
        CTMultidiseaseModule(models_dir, agg=agg),
        MRITumorModule(models_dir, agg=agg),
    ]
    return {module.model_group: module for module in modules}


def model_summary(models_dir: Path, agg: str = "topk_mean") -> dict:
    modules = build_registry(models_dir, agg)
    return {
        name: {"available": module.available(), "version": module.version()}
        for name, module in modules.items()
    }
