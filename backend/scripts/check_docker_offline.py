"""Static Docker offline checklist; no Dockerfile/compose changes and no build/run."""
from __future__ import annotations
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    compose = root / "docker-compose.yml"
    text = compose.read_text(encoding="utf-8") if compose.exists() else ""
    checks = {
        "compose_file_present": compose.exists(),
        "backend_OFFLINE_1": "OFFLINE=1" in text,
        "backend_SLM_ENABLED_0": "SLM_ENABLED=0" in text,
        "models_mount_read_only": "./models:/models:ro" in text,
        "shared_mount_read_only": "./shared:/app/shared:ro" in text,
        "runtime_network_isolation": "UNKNOWN; static compose exposes ports and does not prove egress blocking",
        "runtime_build_and_run": "NOT RUN",
        "Dockerfiles": "UNKNOWN/MISSING from repository scan",
        "host_network_egress": "UNKNOWN; requires runtime verification",
    }
    print(json.dumps({"status": "STATIC_CHECK_ONLY", "checks": checks, "files_changed": "none", "patient_data_read": False}, indent=2))


if __name__ == "__main__":
    main()
