# P2 Docker offline verification checklist

This is a static checklist only. `docker-compose.yml`, Dockerfiles, and compose behavior were not changed.

| Check | Status | Evidence / boundary |
|---|---|---|
| `OFFLINE=1` in backend service | DONE | `docker-compose.yml` environment block |
| `SLM_ENABLED=0` in backend service | DONE | `docker-compose.yml` environment block |
| Models mounted read-only | DONE | `./models:/models:ro` |
| Shared config mounted read-only | DONE | `./shared:/app/shared:ro` |
| Runtime container build/start | NOT RUN | Docker runtime was not started in this task |
| Network egress blocked at runtime | UNKNOWN | Static compose file does not prove host/container egress blocking |
| Dockerfiles available in repository scan | UNKNOWN/MISSING | No Dockerfile found by the read-only scan; compose references build directories |
| Patient/DICOM data included in image or output | NOT RUN | No container build/run performed |

Run the static checker from the repository root:

```text
python backend/scripts/check_docker_offline.py
```

A runtime check would require an explicitly approved Docker environment and must not be reported as complete from this static file alone.
