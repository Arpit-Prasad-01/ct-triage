"""Settings read from environment variables (see docs/API_CONTRACT.md section 10).

Settings are read fresh on every call to get_settings(), so tests can change
environment variables easily.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _find_shared_dir() -> Path:
    """shared/ is next to backend/ in the repo; in Docker we copy it to /app/shared."""
    env = os.getenv("SHARED_DIR")
    if env:
        return Path(env)
    for candidate in (BACKEND_DIR / "shared", REPO_ROOT / "shared"):
        if candidate.exists():
            return candidate
    return REPO_ROOT / "shared"


@dataclass(frozen=True)
class Settings:
    demo_mode: str = "auto"            # auto = demo only for modules without weights | on | off
    offline: bool = False              # OFFLINE=1 -> no outbound network except localhost
    slm_enabled: bool = False
    slm_model: str = "qwen2.5:3b"
    slm_timeout_seconds: float = 5.0
    ollama_host: str = "http://127.0.0.1:11434"
    data_dir: Path = Path("./data_store")
    models_dir: Path = Path("./models")
    shared_dir: Path = Path("../shared")
    agg: str = "topk_mean"             # max | topk_mean  (slice -> study aggregation)
    cors_origins: tuple = field(default_factory=tuple)
    max_upload_mb: int = 500
    min_ct_slices: int = 5
    midline_threshold_mm: float = 5.0

    @property
    def registry_path(self) -> Path:
        return self.shared_dir / "findings_registry.json"

    @property
    def urgency_path(self) -> Path:
        return self.shared_dir / "urgency_policy.yaml"

    @property
    def disclaimer_path(self) -> Path:
        return self.shared_dir / "disclaimer.json"


def get_settings() -> Settings:
    origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    return Settings(
        demo_mode=os.getenv("DEMO_MODE", "auto").lower(),
        offline=_env_bool("OFFLINE", False),
        slm_enabled=_env_bool("SLM_ENABLED", False),
        slm_model=os.getenv("SLM_MODEL", "qwen2.5:3b"),
        slm_timeout_seconds=float(os.getenv("SLM_TIMEOUT_SECONDS", "5")),
        ollama_host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
        data_dir=Path(os.getenv("DATA_DIR", "./data_store")),
        models_dir=Path(os.getenv("MODELS_DIR", str(REPO_ROOT / "models"))),
        shared_dir=_find_shared_dir(),
        agg=os.getenv("AGG", "topk_mean").lower(),
        cors_origins=tuple(origins),
        max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "500")),
        min_ct_slices=int(os.getenv("MIN_CT_SLICES", "5")),
        midline_threshold_mm=float(os.getenv("MIDLINE_THRESHOLD_MM", "5.0")),
    )
