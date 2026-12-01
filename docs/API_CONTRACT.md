# API + Module Contract (single source of truth)

Sab teeno parts (P1 ML, P2 pipeline, P3 app) is contract ko follow karte hain. Contract badalna ho to teeno ko batao aur is file ko update karo.

Source of truth for findings: `shared/findings_registry.json` (backend, Streamlit aur website teeno isi ko padhte hain). Urgency rules: `shared/urgency_policy.yaml`. Disclaimer text: `shared/disclaimer.json`.

## 1. Repo layout
```
ct-triage/
  README.md  PROJECT_CONTEXT.md  Makefile  docker-compose.yml  .env.example  .gitignore
  docs/                      # guide (A-to-Z), checklists, prompts
  shared/                    # findings_registry.json, urgency_policy.yaml, disclaimer.json
  backend/                   # FastAPI + pipeline + modules   (P2 owns pipeline, P1 owns models)
    app/main.py  app/schemas.py  app/config.py  app/db.py
    app/api/routes.py
    app/pipeline/{dicom_io,preprocess,input_guard,metrics,midline,aspects,urgency,report,slm,orchestrator}.py
    app/modules/{base,registry,...one file per model_group}.py
    app/demo/synthetic.py    # synthetic demo volumes (NOT real patient data)
    tests/
    requirements.txt  Dockerfile
  streamlit_app/             # clinician app (P3)
  website/                   # React + Vite + Tailwind website (P3)
  ml/                        # training/eval/export scripts + Kaggle notebooks (P1)
  models/                    # *.onnx + model_card.json  (git-ignored except cards)
  data/                      # raw datasets (git-ignored)
  scripts/                   # helper scripts
  deck/                      # presentation material
```

## 2. Volume (internal object)
```python
@dataclass
class Volume:
    modality: str            # "CT" | "MRI"
    array: np.ndarray        # CT: HU, shape (Z,Y,X). MRI/2D image: float intensity (Z,Y,X) (Z=1 for single image)
    spacing_mm: tuple        # (dz, dy, dx); (None,None,None) if unknown
    source: str              # "dicom" | "image" | "nifti" | "demo"
    meta: dict               # ANONYMISED metadata only (no name/ID/DOB)
```

## 3. Module interface (one class per model_group in the registry)
```python
class FindingModule(Protocol):
    model_group: str
    finding_ids: list[str]            # registry ids this module produces
    def available(self) -> bool: ...  # True if weights exist at models/<model_group>.onnx
    def predict(self, vol: Volume) -> list[Finding]: ...
```
- Agar weights nahi hain -> module **demo mode** me chalta hai: deterministic synthetic output, `status="demo-only"`, `demo=true`. App end-to-end chalta rahe, jab tak real model na aaye.
- Real model aate hi file `models/<model_group>.onnx` + `models/<model_group>.model_card.json` rakho; koi code change nahi.
- model_card.json: `{"model_group","version","trained_on":[dataset ids],"input":{"size":[H,W],"channels":3,"windows":["brain","subdural","bone"]},"classes":[...],"metrics":{"internal":{...},"external_cq500":{...}},"int8":bool,"latency_ms_per_slice_cpu":float,"date_trained":"..."}`
- Status UI me registry se aata hai, lekin model_card me metrics hon to `validated/screening` ka badge numbers ke saath dikhao.

## 4. Finding (JSON)
```json
{
  "id": "ct_ich_subdural",
  "name_en": "Subdural hemorrhage", "name_hi": "सबड्यूरल हेमाटोमा",
  "modality": "CT", "compartment": "extra_axial",
  "probability": 0.91, "positive": true,
  "status": "screening", "demo": false,
  "details": {"slice_range": [12, 21], "class": null, "extra": {}},
  "has_overlay": true
}
```

## 5. AnalysisResult (JSON)
```json
{
  "case_id": "c_20261128_0001",
  "modality": "CT",
  "series": {"num_slices": 30, "spacing_mm": [5.0, 0.45, 0.45], "source": "dicom"},
  "findings": [ /* Finding[] for all modules that ran */ ],
  "metrics": {
    "hemorrhage_detected": true,
    "subtypes": ["Subdural", "Intraparenchymal"],
    "subtype_probabilities": {"epidural": 0.02, "subdural": 0.91, "subarachnoid": 0.1, "intraparenchymal": 0.77, "intraventricular": 0.05},
    "estimated_volume_cm3": 18.5,
    "slice_range": [12, 21],
    "midline_shift_flag": true,
    "midline_shift_mm_estimate": 6.2,
    "aspects_estimate": {"score": null, "label": "estimate - not validated"}
  },
  "urgency": {"level": "CRITICAL", "label_en": "...", "label_hi": "..."},
  "note": {"en": "...", "hi": "...", "whatsapp": "...", "generator": "template|slm", "schema_valid": true},
  "model_versions": {"ct_ich_cls": "demo", "...": "..."},
  "latency_ms": {"preprocess": 0, "inference": 0, "metrics": 0, "note": 0, "total": 0},
  "demo_mode": true,
  "disclaimer": {"en": "...", "hi": "..."},
  "created_at": "ISO-8601"
}
```
Rules: numbers **sirf code se** aate hain (volume, shift, probabilities). Note generator (template ya SLM) sirf unhe shabdon me likhta hai. SLM output JSON-schema se validate hota hai; invalid ho to template fallback (`generator="template"`).

## 6. Endpoints (prefix `/api/v1`)
| Method | Path | Kaam |
|---|---|---|
| GET | `/health` | `{status, demo_mode, models:{group:{available,version}}}` |
| GET | `/findings` | registry (as JSON) + per-module availability |
| POST | `/analyze` | multipart: `files[]` (DICOM files / a .zip of a series / PNG-JPG images / NIfTI). Returns `AnalysisResult`. Query: `modality=auto|CT|MRI`, `lang=en|hi` |
| POST | `/demo/{demo_case}` | Synthetic demo case run (`ct_subdural`, `ct_midline`, `ct_normal`, `ct_multi`, `mri_tumor`) |
| GET | `/cases` | worklist: cases sorted by urgency then time |
| GET | `/cases/{id}` | AnalysisResult |
| GET | `/cases/{id}/slices/{i}?window=brain|subdural|bone|raw` | PNG slice |
| GET | `/cases/{id}/overlay/{finding_id}/{i}` | PNG overlay (mask or Grad-CAM-style heatmap) |
| GET | `/cases/{id}/report.pdf` | PDF referral note (EN + HI) |
| DELETE | `/cases/{id}` | delete case |

Errors: `{"error": {"code": "...", "message": "..."}}` with codes:
`NOT_DICOM`, `NOT_HEAD`, `UNSUPPORTED_MODALITY`, `TOO_FEW_SLICES`, `TOO_LARGE`, `CORRUPT_FILE`, `MODEL_ERROR`.
Input guard checks: readable image data, Modality tag CT/MR (or image upload), BodyPartExamined/series description when present (reject CHEST/ABDOMEN), plausible matrix + slice count, not too large.

## 7. Urgency
`shared/urgency_policy.yaml` (placeholder defaults, mentor/clinician review needed). First matching rule wins.

## 8. Report / note
- `note.en`, `note.hi` (Devanagari), `note.whatsapp` (max ~400 chars, plain text, no emojis needed).
- PDF: page-1 summary (urgency banner, findings table with status badges, metrics, note EN+HI), page-2 key slices with overlay, footer disclaimer. Hindi in PDF needs a Devanagari TTF font (e.g. Noto Sans Devanagari) bundled in `backend/app/assets/fonts/`.

## 9. Privacy rules (code level)
- Strip PatientName/ID/BirthDate/etc. at read time; never log pixel data or metadata.
- Cases stored locally (SQLite + files) with a delete endpoint; no outbound network calls in the offline build (`OFFLINE=1` must fail loudly if anything tries to call out).

## 10. Config (env)
`DEMO_MODE=auto` (auto = demo only for modules without weights) | `OFFLINE=1` | `SLM_ENABLED=0|1` | `SLM_MODEL=qwen2.5:3b` | `DATA_DIR=./data_store` | `MODELS_DIR=./models`

## 11. ONNX model I/O + explainability (CAM) contract
- Classification models (`ct_ich_cls`, `ct_multidisease`, `ct_tumor`, `mri_tumor`, `mri_dementia`): input `images` float32 `(N,3,H,W)` (3 channels = brain/subdural/bone windows for CT; replicated normalised channel for MRI). Outputs: `logits` `(N,num_classes)` and `features` `(N,C,h,w)` (last conv feature map, before global average pooling).
- Sidecar `models/<model_group>.cam.npy` = classifier weight matrix `(num_classes, C)`. Heatmap for class k = `relu(sum_c W[k,c] * features[c])`, upsampled + normalised (classic CAM). Backend `pipeline/explain.py` implements this; works with ONNX Runtime (no gradients needed).
- Multi-label (`ct_ich_cls`): sigmoid on logits, classes in order `[any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural]` (RSNA order). Multi-class (`ct_multidisease`): softmax, classes `[hemorrhage, ischemic_stroke, hydrocephalus, skull_fracture, normal]`; `ct_tumor`: `[hemorrhage, ischemia, tumor, healthy]`; `mri_tumor`: `[glioma, meningioma, pituitary, no_tumor]`; `mri_dementia`: `[non_demented, very_mild, mild, moderate]`.
- Segmentation models (`ct_ich_seg`, `ct_phe`, `mri_ms`): input `images` `(N,3,H,W)`, output `mask_logits` `(N,1,H,W)`.
- Study-level probability = aggregate over slices (default: max of top-k mean, configurable `AGG=max|topk_mean`).
- model_card.json lists `classes` in the exact output order.
