# API and module contract

Shared contract between the models, the pipeline and the web app. Findings come from `shared/findings_registry.json`, urgency rules from `shared/urgency_policy.yaml` and the disclaimer from `shared/disclaimer.json`.

## 1. Layout
`backend/` (API, pipeline, modules), `website/` (web app), `ml/` (training and export), `models/` (ONNX files and model cards), `shared/` (configuration and mock data).

## 2. Volume (internal object)
`modality` (CT or MRI), `array` (CT in HU, shape Z,Y,X), `spacing_mm` (dz,dy,dx; unknown values are null), `source` (dicom, image, nifti, demo) and `meta` (anonymised metadata only).

## 3. Module interface
One class per model group, with `model_group`, `finding_ids`, `available()` and `predict(volume)`. A module without weights runs in demo mode: deterministic synthetic output labelled `demo-only`. To add a real model, place `models/<group>.onnx` and `models/<group>.model_card.json`.

## 4. Finding
Fields: `id`, `name_en`, `name_hi`, `modality`, `compartment`, `probability`, `positive`, `status`, `demo`, `details`, `has_overlay`.

## 5. AnalysisResult
Fields: `case_id`, `modality`, `series`, `findings`, `metrics`, `urgency`, `note` (en, hi, whatsapp, generator, schema_valid), `model_versions`, `latency_ms`, `demo_mode`, `disclaimer`, `created_at`. The exact schema is in `backend/app/schemas.py`. Numbers come only from code; the note generator only words them.

## 6. Endpoints (prefix `/api/v1`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service and model availability |
| GET | `/findings` | Findings registry |
| POST | `/analyze` | Upload a study (sign-in required) |
| GET or POST | `/demo/{case}` | Synthetic demo case (sign-in required) |
| GET | `/cases`, `/cases/{id}` | Case list and detail |
| GET | `/cases/{id}/slices/{i}` | Slice image (`window` query) |
| GET | `/cases/{id}/overlay/{finding_id}/{i}` | Overlay image |
| GET | `/cases/{id}/experimental-mask/{i}` | Experimental segmentation mask |
| GET | `/cases/{id}/report.pdf` | PDF note |
| DELETE | `/cases/{id}` | Delete a case |
| POST | `/auth/signup`, `/auth/login`, `/auth/google`, `/auth/logout` | Accounts |
| GET | `/auth/me` | Current user |

Errors use `{"error": {"code": "...", "message": "..."}}`. Codes: `NOT_DICOM`, `NOT_HEAD`, `UNSUPPORTED_MODALITY`, `TOO_FEW_SLICES`, `TOO_LARGE`, `CORRUPT_FILE`, `MODEL_ERROR`.

## 7. Urgency
Rules in `shared/urgency_policy.yaml`; the first matching rule wins. The defaults have not had clinical review.

## 8. Report
The note exists in English, Hindi and a short message form. The PDF is English only.

## 9. Privacy rules
Patient identifiers are stripped at read time. Pixel data and metadata are not logged. Cases are stored locally and can be deleted.

## 10. Configuration
`DEMO_MODE`, `OFFLINE`, `SLM_ENABLED`, `SLM_MODEL`, `DATA_DIR`, `MODELS_DIR`, `AGG`, `CORS_ORIGINS`. See `.env.example`.

## 11. ONNX input and output
- Classifiers take `images` (N,3,H,W) and return `logits` (N,classes) and `features` (N,C,h,w).
- `ct_ich_cls` is multilabel (sigmoid): any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural.
- `ct_multidisease` is multiclass (softmax): hemorrhage, ischemic_stroke, hydrocephalus, skull_fracture, normal.
- `mri_tumor` is multiclass: glioma, meningioma, pituitary, no_tumor.
- Segmentation returns `mask_logits` (N,1,H,W).
- Study score aggregation is set by `AGG` (`max` or `topk_mean`).
- Model cards list classes in output order.
