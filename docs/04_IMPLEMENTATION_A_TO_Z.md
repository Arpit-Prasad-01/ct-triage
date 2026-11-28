# 04 - Implementation A se Z (3 persons)

Steps dependency order me hain. Time/sequence team decide karti hai (blocks ke liye `00_START_HERE.md`). Har step ka **Done when** pass/fail test hai. Code AI se likhwana ho to `09_AI_PROMPTS.md` ke prompts.

## Step 0 - Shared setup (teeno, sabse pehle)
1. Repo clone; branches `p1-ml`, `p2-pipeline`, `p3-app`; teeno ko GitHub collaborator access.
2. `python -m venv .venv`, `pip install -r backend/requirements.txt`, `make dev` (backend demo-mode me chalna chahiye).
3. **Data access requests aaj hi**: Kaggle (RSNA rules accept), PhysioNet account + DUA (CT-ICH), INSTANCE form email, APIS registration, MSLesSeg agreement, IEEE DataPort login. Jo na mile, uske bina aage badho.
4. `docs/10_PROGRESS_CHECKLIST.md` me names likho (P1/P2/P3).
Done when: teeno ke laptop par demo mode chalta hai; requests bheji gayi.

---
## PERSON 1 - ML models (`ml/`, `models/`)
| # | Kaam | Kaise | Done when |
|---|---|---|---|
| 1 | Data download + audit | `ml/DATASETS.md` ke steps; RSNA ka subset (poora nahi); CQ500, TBI-HemoCT, NeuroVision-CT, IEEE CT, Mendeley MRI tumor, BRISC; data card (source, size, licence); patient-wise split files | Har dataset notebook me load; split files saved |
| 2 | ICH classifier | `train_ich_cls.py`: 3-window input, MobileNetV3/ResNet18, AMP, weighted loss, budget flag (epochs/time); labels `[any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural]` | Val AUC per class likha; checkpoint saved |
| 3 | External test | `eval_external_cq500.py`: slice -> study (max / top-k mean); AUC, sens/spec + 95% CI | CQ500 numbers JSON me |
| 4 | Multi-disease (NeuroVision) | `train_multidisease.py` 5 classes | Metrics + confusion matrix |
| 5 | Segmentation + volume data | Mask dataset mile to `train_seg_ich.py`; warna `make_pseudo_masks.py` (BHX boxes + threshold, "pseudo") | Dice held-out par; overlay images |
| 6 | Tumor models | `train_ct_tumor.py` (IEEE, dataset ke andar), `train_mri_tumor.py` (Mendeley) | Metrics |
| 7 | Bonus | `train_mri_dementia.py` (demo-only), `train_seg_ms.py` (agar data mila), PHE | Model ya "skipped" note |
| 8 | Export | `export_onnx.py` -> `logits`+`features` (+`cam.npy`), `quantize_int8.py`, `benchmark_latency.py` | `models/*.onnx` + model_card + latency table |
| 9 | Final numbers | Har model_card me metrics; registry status update (validated/screening) | Cards complete |
Tips: Kaggle me notebook ko "save version" se background run karo; checkpoint har epoch; mixed precision on.

## PERSON 2 - Pipeline, safety, testing (`backend/app/pipeline`, `backend/tests`)
| # | Kaam | Kaise | Done when |
|---|---|---|---|
| 1 | DICOM read + anonymise | series sort (ImagePositionPatient/InstanceNumber), slope/intercept -> HU, spacing | Sample series sahi HU/spacing |
| 2 | Preprocess | windows brain W80/L40, subdural W200/L80, bone W2800/L600; resize; MRI percentile normalise | Same function train + app me |
| 3 | Input guard | codes `NOT_DICOM, NOT_HEAD, UNSUPPORTED_MODALITY, TOO_FEW_SLICES, TOO_LARGE, CORRUPT_FILE` | Galat input tests pass |
| 4 | Metrics | volume = voxels x dx*dy*dz / 1000; slice range; subtypes | Known-volume test pass |
| 5 | Midline / mass effect | classical heuristic (brain mask, ideal midline vs deep-structure centroid, mm via spacing) + CQ500-label based flag; "heuristic estimate" | Synthetic known-shift test; CQ500 sens/spec |
| 6 | Explain | CAM from ONNX features + cam.npy; mask overlays | Overlay PNG sahi |
| 7 | Urgency | `shared/urgency_policy.yaml` evaluator (safe, no eval) | Policy tests |
| 8 | Note | template EN/HI/WhatsApp; optional Ollama SLM + pydantic schema; fallback | Valid-note rate measured |
| 9 | ASPECTS (experimental) | infarct mask se simple 10-region grid; label "estimate - not validated" | UI/PDF me label |
| 10 | Real models jodna | `models/` me ONNX aate hi `available()` true; e2e demo pack | Demo cases sahi output |
| 11 | Test suite + log | unit, e2e, wrong input, offline, perf, privacy (`06_TESTING_VALIDATION.md`) | Test log + failure gallery |

## PERSON 3 - App, website, deploy, docs
| # | Kaam | Kaise | Done when |
|---|---|---|---|
| 1 | Backend run + routes | `backend/` FastAPI per contract; SQLite; CORS | `/health`, `/analyze`, `/demo/*` chalte |
| 2 | Streamlit app | Analyze, Viewer (slider, window, overlay), Worklist, Catalog, Report, Compare (volume over repeat scans) | Demo cases UI me |
| 3 | Website | `05_WEBSITE_STRUCTURE.md`: Home, Brain Explorer, Analyze, Catalog, How it works, Team | `npm run build` pass; Vercel link |
| 4 | PDF referral | ReportLab, EN+HI (Noto Sans Devanagari), disclaimer | Hindi sahi render |
| 5 | Docker | `docker-compose up` se backend + Streamlit; offline test | Clean machine par chalta |
| 6 | Hosted demo | `07_DEPLOYMENT.md` | Phone se link khulta |
| 7 | Docs/README | README, screenshots, model cards links, licences | README complete |
| 8 | Report + PPT | `08_REPORT_AND_PPT_GUIDE.md`; sab members apna section | Report + PPT ready |

## Last (sab milkar)
Integration test, report numbers final, demo rehearsal (3-4 cases + backup recording), viva Q&A (`08` + `13`-style list), har member poora flow explain kare.
