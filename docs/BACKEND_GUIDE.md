# Backend guide

The backend lives in `backend/app/` and is a FastAPI application. This guide explains every file and the order in which a request moves through them.

## Request lifecycle (analyze)

1. `main.py` receives the HTTP request; `auth.py` checks the session cookie.
2. `api/routes.py` accepts the uploaded files.
3. `pipeline/orchestrator.py` runs the stages in order: `input_guard` -> `dicom_io` -> `preprocess` -> module inference -> `urgency` -> `report`.
4. `db.py` stores the case under the signed-in account.
5. The response returns findings, urgency, note and a case id. The slice viewer and PDF are separate routes.

## Top-level files

| File | Purpose |
|---|---|
| `main.py` | Creates the app, registers middleware (CORS) and routers |
| `config.py` | Reads settings from environment variables (demo mode, offline flag, paths, aggregation, origins) |
| `auth.py` | Email and Google sign-in, signed session cookies, scrypt password hashing |
| `db.py` | Per-account case storage and history |
| `errors.py` | Error types, including `PipelineError`, mapped to clear API messages |
| `schemas.py` | Request and response models |
| `report_pdf.py` | Builds the downloadable PDF with the safety statement |

## `api/`

| File | Purpose |
|---|---|
| `routes.py` | All endpoints: analyze, case list and detail, slice images, overlay, delete, PDF |

## `pipeline/`

| File | Purpose |
|---|---|
| `input_guard.py` | Rejects single slices, non-DICOM files and corrupt DICOM before any processing |
| `dicom_io.py` | Reads the series, sorts slices, converts to Hounsfield units |
| `preprocess.py` | Brain, subdural and bone windows; MRI preprocessing |
| `orchestrator.py` | Runs the whole pipeline and assembles the result |
| `urgency.py` | Applies the rule policy in `shared/urgency_policy.yaml` |
| `report.py` | Template-based note built from measured outputs |
| `slm.py` | Optional local language-model note (disabled by default; the template is the fallback) |
| `midline.py` | Midline-shift heuristic (a flag, not a trained model) |
| `metrics.py` | Helper measurements such as hemorrhage volume (not exposed as a reliable result) |
| `aspects.py` | Experimental ASPECTS estimate, always shown as unvalidated |
| `explain.py` | Class-activation-map helpers (not yet integrated into the live UI) |
| `experimental_seg.py` | Experimental hemorrhage segmentation overlay |

## `modules/`

| File | Purpose |
|---|---|
| `base.py` | Common interface every model module implements |
| `ct_ich_cls.py` | Hemorrhage classification (ONNX) |
| `ct_multidisease.py` | Multi-finding CT classification (ONNX) |
| `mri_tumor.py` | MRI tumor classification (ONNX) |
| `ct_ich_seg.py` | Experimental segmentation (ONNX) |
| `registry.py` | Loads modules once and maps findings to modules |

## `demo/`

| File | Purpose |
|---|---|
| `synthetic.py` | Deterministic synthetic outputs for modules without trained weights (demo mode) |

## Tests (`backend/tests/`)

Cover DICOM sorting and HU conversion, API routes, account isolation (one account cannot read or delete another's cases) and test-pack matching. Run `python -m pytest backend/tests -q`.
