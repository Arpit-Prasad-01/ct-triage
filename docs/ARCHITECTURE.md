# Architecture

CT-Triage AI is a decision-support prototype. A web app sends a DICOM study to a Python backend, which validates it, runs local ONNX models and returns findings, an urgency level and a draft note. It supports prioritisation only and never produces a diagnosis.

## End-to-end flow

```
Browser (React)
   |  upload DICOM study (authenticated)
   v
FastAPI backend
   1. Input guard        reject single slices, non-DICOM and corrupt files
   2. DICOM decode       sort slices, rescale to Hounsfield units (HU)
   3. Preprocessing      CT windows: brain, subdural, bone (MRI has its own path)
   4. ONNX modules       classification per slice, aggregated per study
   5. Urgency policy     rule-based level from shared/urgency_policy.yaml
   6. Template note      text built from measured outputs
   7. Case storage       saved under the signed-in account
   8. (optional) experimental segmentation overlay, display only
   v
Viewer (slices, windows, zoom) and PDF report
```

## Components

| Component | Location | Responsibility |
|---|---|---|
| Website | `website/` | Pages, slice viewer, upload, history, PDF download, 3D brain views |
| API | `backend/app/api/routes.py` | Analyze, case list and detail, slices, overlay, delete, PDF |
| Pipeline | `backend/app/pipeline/` | Everything between upload and result |
| Modules | `backend/app/modules/` | One wrapper per model family, all with the same interface |
| Auth and storage | `backend/app/auth.py`, `db.py` | Sessions, password hashing, per-account cases |
| Report | `backend/app/report_pdf.py`, `pipeline/report.py` | Template note and PDF |
| Shared config | `shared/` | Findings registry, urgency policy, disclaimer |
| Training | `ml/` | Training, evaluation and ONNX export scripts |

## Models

| Module | Task | Notes |
|---|---|---|
| `ct_ich_cls` | Hemorrhage: any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural | MobileNetV3-small backbone with one linear head (multilabel sigmoid), 224 x 224 input, three CT windows as channels |
| `ct_multidisease` | Other CT findings (NeuroVision classes) | Same architecture family |
| `mri_tumor` | Glioma, meningioma, pituitary, no tumor | Same architecture family |
| `ct_ich_seg` | Hemorrhage mask | Experimental; display only; never changes urgency |

Study-level scores aggregate slice scores with `AGG=max` (configurable, `topk_mean` also supported). FP32 ONNX files are the accuracy evidence. INT8 files exist, but accuracy parity has not been established.

## Findings status

Every finding carries a status from `shared/findings_registry.json`: `validated`, `screening`, `demo-only` or `experimental`. Modules without trained weights run in demo mode (deterministic synthetic output) and are labelled `demo-only`.

## Urgency and safety rules

- Urgency comes from a rule policy over model outputs. It is not a calibrated clinical probability.
- A small or empty segmentation mask never lowers urgency.
- Every PDF states that it is a research prototype, not a diagnosis, and that a radiologist or doctor must be consulted.

## Security and privacy

- Local ONNX inference, so images need not leave the machine.
- Signed eight-hour session cookies, scrypt password hashing, Google ID-token verification.
- Cases are stored per account, and automated tests check that one account cannot read or delete another's cases.
- No patient data, DICOM or model weights are committed.
- Not yet implemented: email verification, password recovery, rate limiting, server-side session revocation.

## Deployment topologies

| Topology | Use |
|---|---|
| Local (backend plus website) | Real inference and the live demo |
| Vercel (website, demo mode) | Public link with bundled sample results |

See `DEPLOYMENT.md` for commands and `LIMITATIONS.md` for known gaps.
