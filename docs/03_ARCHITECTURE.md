# 03 - Architecture aur Tech Stack

## Pipeline
```
Upload (DICOM / zip / PNG / NIfTI)
   -> Input guard  (CT/MRI? head? slices? size?)           [P2]
   -> Read + anonymise + HU/intensity                      [P2]
   -> Preprocess (3 windows: brain/subdural/bone, resize)  [P2]
   -> Modules (registry-driven, one per model_group)       [P1 models, P2 glue]
        ct_ich_cls (any + 5 subtypes)   ct_ich_seg (mask)
        ct_multidisease (infarct/hydrocephalus/fracture)    ct_tumor   ct_phe
        ct_midline + ct_mass_effect      mri_tumor  mri_dementia  mri_ms
   -> Metrics: volume cm3, slice range, subtype probs, midline flag/mm   [P2]
   -> Explain: CAM heatmaps / mask overlays                  [P2]
   -> Urgency policy (yaml)                                   [P2]
   -> Note: template EN/HI/WhatsApp  (+ optional local SLM, schema-validated)  [P2]
   -> Store (SQLite + files)  -> API (FastAPI)               [P3]
   -> Streamlit clinician app + React website + PDF          [P3]
```
Rule: **numbers code se.** Note abhi hamesha template se banta hai (SLM_ENABLED=0, SLM real run NOT RUN). Optional local SLM sirf shabd likh sakta hai; fail ho to template fallback.

## Module idea (kaam divide karne ka tarika)
Har bimari = ek plug-in module, same interface (`docs/API_CONTRACT.md` section 3). Weights `models/<group>.onnx` rakhte hi module real ho jata hai; tab tak **demo mode** (synthetic output, "demo-only" badge). Isse teeno log alag-alag kaam kar sakte hain aur app hamesha chalta rehta hai.

## Kya kahan chalega
| Cheez | Kahan | Note |
|---|---|---|
| Training | Kaggle notebooks (free GPU, weekly quota limited) / Colab | P1 |
| Offline hospital version | Docker (FastAPI + Streamlit + SQLite + ONNX + optional Ollama) | Laptop/CPU, no internet |
| Hosted demo | Streamlit/FastAPI host (verify free-tier limits) ya laptop + tunnel | Template note; SLM hosted par heavy |
| Website | Vercel/Netlify (static React), mock mode default | P3 |

## Tech stack
| Layer | Tools |
|---|---|
| ML | PyTorch, torchvision (MobileNetV3/ResNet18), compact U-Net, ONNX, onnxruntime INT8 |
| Medical I/O | pydicom, nibabel (NIfTI), SimpleITK/OpenCV (optional) |
| Backend | FastAPI, Uvicorn, pydantic v2, SQLite |
| Note/PDF | Template + Ollama (Qwen2.5-3B / Phi-3-Mini, optional), ReportLab + Noto Sans Devanagari |
| Clinician app | Streamlit (+ Plotly/Matplotlib) |
| Website | React + Vite + TypeScript + Tailwind, react-router |
| Deploy | Docker, docker-compose, Vercel |
| Test | pytest, FastAPI TestClient, Streamlit AppTest, Playwright (screenshots) |

## Explainability
Classifiers GAP ke saath: ONNX outputs `logits` + `features`; sidecar `cam.npy` se classic CAM numpy me (gradient nahi chahiye). Segmentation: mask overlay.

## Privacy
Metadata anonymise at read; pixel/meta log nahi; delete endpoint; `OFFLINE=1` me outbound call par error.

## Performance claims
Synopsis target: 30-slice series < 500 ms CPU. Benchmark FP32 vs INT8, aur realistic 200-slice series par bhi; actual numbers likho. "Sub-second" sirf CNN ke liye; end-to-end (SLM ke saath) alag batao.
