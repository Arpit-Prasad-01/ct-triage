# P2 Explained — Pipeline + Safety + Testing

## Simple flow

```text
files -> dicom_io -> input_guard -> preprocess -> modules/registry
      -> metrics + midline + ASPECTS placeholder -> urgency -> report/SLM
      -> AnalysisResult (JSON)
```

P2 is an offline research-prototype decision-support pipeline. It is not a medical device and it does not make a diagnosis. A treating physician must confirm every result.

## File-by-file viva notes

### `backend/app/pipeline/dicom_io.py`
**What/why:** Upload formats ko ek internal `Volume` object me convert karta hai. DICOM slices ko ImagePositionPatient, phir InstanceNumber se sort karta hai; CT pixels ko `slope * pixel + intercept` se HU me convert karta hai. **Input:** DICOM files/ZIP, PNG/JPG, NIfTI. **Output:** modality, `(Z,Y,X)` float32 array, spacing, source, technical metadata. **Example:** two CT files at z=5 and z=10 return sorted z order and 5 mm spacing. **Limit:** missing DICOM geometry/spacing remains `None`; patient fields are intentionally not copied.

### `backend/app/pipeline/input_guard.py`
**What/why:** Wrong body part, wrong modality, corrupt data, short CT series, and oversized upload ko model se pehle block karta hai. **Input:** files and requested modality. **Output:** validated `Volume` or contract `PipelineError`. **Example:** `CHEST` metadata returns `NOT_HEAD`. **Limit:** absent head tags are allowed because anonymised DICOM often omits them; this is not a clinical body-part classifier.

### `backend/app/pipeline/preprocess.py`
**What/why:** Training ke same input tensor banata hai: 224x224, 3 channels, float32, ImageNet mean/std. CT uses brain 80/40, subdural 200/80, bone 2800/600 windows. MRI uses 1–99 percentile grayscale copied to 3 channels. **Input:** `Volume`. **Output:** `(Z,3,224,224)` tensor and warnings. **Example:** CT slice gets three different window channels. **Limit:** multidisease JPG preprocessing ka correct DICOM window verified nahi hai; warning is emitted.

**Segmentation orientation note:** P1 preparation `ml/prepare_seg_data.py` NIfTI LAS ko `transpose(2,1,0)[:,::-1,:]` se axial view banata hai. P2 `backend/app/pipeline/dicom_io.py` DICOM ko mainly `ImagePositionPatient[2]`/`InstanceNumber` se sort karta hai aur `ImageOrientationPatient` se reorient nahi karta. Isliye DICOM orientation training LAS axial view se match karta hai ya nahi, code se establish nahi hota: **MISSING**. Segmentation ko `analyze()` mein integrate nahi kiya gaya.

### `backend/app/modules/base.py`
**What/why:** ONNX Runtime adapter, sigmoid/softmax, study aggregation, model-card version, and registry metadata common code me rakhta hai. **Input:** `Volume` and model path. **Output:** `Finding[]`. **Example:** ICH logits use sigmoid; multidisease logits use softmax. **Limit:** real weights are not in git; missing model raises `MODEL_ERROR` instead of inventing a scan result.

### `backend/app/modules/ct_ich_cls.py`, `ct_multidisease.py`, `mri_tumor.py`
**What/why:** Each model group ka exact class order and modality define karta hai. **Input:** matching CT/MRI volume. **Output:** findings with probability, status, and no fake demo values for real upload. **Example:** `ct_ich_cls` uses `AGG=max` as required by P1 status. **Limit:** real-model testing is pending because `.onnx` and `.cam.npy` are not in git.

### `backend/app/modules/registry.py` and `modules/__init__.py`
**What/why:** Modules ko name se discover karta hai and availability/version summary deta hai. **Input:** models directory. **Output:** registry or health-style summary. **Example:** `ct_ich_cls: {available: false, version: unavailable}`. **Limit:** only the three P1-backed classification groups are wired; segmentation remains unavailable.

### `backend/app/modules/ct_ich_seg.py`
**What/why:** `ct_ich_seg` ka standalone ONNX adapter hai. **Input:** raw HU `(N,H,W)`; dedicated path teen windows, antialias bilinear 256 resize, 8-bit rounding, phir `/255` + ImageNet normalization exactly once karta hai. **Output:** ONNX `mask_logits` ko caller ke `native_size` par bilinear `align_corners=False` resize karke sigmoid threshold `0.80` se mask banata hai. **Status/warning:** `experimental/demo-only`; chhota ya khali mask bleed rule out ya urgency kam karne ke liye use nahi hoga. Missing model par `MODEL_ERROR`/unavailable status aata hai; fake mask ya volume nahi banata. Synthetic contract check `backend/tests/test_ct_ich_seg.py` me hai; ise real-model validation na samjhein.

### `backend/benchmarks/benchmark_ct_ich_seg.py` and `ml/compare_seg_preprocessing.py`
**What/why:** Pehla CLI 30 aur 200 slices ke liye preprocessing, `session.run`, aur postprocessing timing alag report karta hai. Optional full-pipeline timing alag hai aur output mein saaf likha jata hai ki `analyze()` mein segmentation excluded hai. Doosra same synthetic HU input par P1 source-cell preparation (windows, antialias bilinear 256, 8-bit rounding) ko unchanged P2 pipeline preprocessing se compare karke max/mean difference deta hai. **Limit:** real model, real patient data aur target-CPU timing pending hain; pipeline preprocessing change nahi kiya gaya.

### Owner-reported segmentation evidence
Training fix `852cb3d` aur segmentation card `ec9b3d3` branch `origin/p1-docs-final` par hain; is P2 branch mein abhi merge nahi hue. Owner-reported run: 33/6/12 scans, 40 epochs, VAL-selected threshold `0.80`, VAL mean Dice `0.682`, TEST n=12 mean Dice `0.493`, mean volume error `51.71 cm3`; CT-108 ke bina n=11 Dice `0.538`, error `11.78 cm3`, aur CT-108 predicted `2.5` vs actual `493.4 cm3` (cause unknown). Random parity batches 1/2/5/30 reportedly pass; latency measure nahi hui. In values ko independently verified repo metrics na samjhein.

### Future integration plan — not implemented in P2
Registry/`analyze()` integration is intentionally not done. Future plan: a real segmentation mask plus complete `[dz, dy, dx]` spacing se `mask.sum() * dz * dy * dx / 1000` volume niklega; mask/spacing missing ho to volume `null` rahega. Segmentation ko urgency kam karne wala signal nahi banaya jayega: small/empty mask negative evidence nahi hogi, existing ICH classifier/urgency path unchanged rahega, aur result warning mein experimental/demo-only limitation dikhegi.

### `backend/app/pipeline/metrics.py`
**What/why:** Numeric facts code se calculate karta hai. **Input:** optional boolean mask, spacing, findings. **Output:** bleed flag, subtype probabilities, slice range, volume. **Example:** 8 voxels at 2x2x2 mm = 0.064 cm3. **Limit:** no mask or unknown spacing means volume `None`; attention heatmaps are never used as masks.

### `backend/app/pipeline/midline.py`
**What/why:** Transparent classical heuristic se possible lateral shift ka flag/estimate deta hai. **Input:** volume and spacing. **Output:** flag, millimetres, `heuristic estimate` label. **Example:** synthetic bright region shifted right produces a positive flag. **Limit:** no validation claim; uniform/unreliable input returns `None`.

### `backend/app/pipeline/explain.py`
**What/why:** Contract ke CAM formula se feature maps + `.cam.npy` classifier weights se attention heatmap and PNG overlay banata hai. **Input:** features, weights, image. **Output:** normalized heatmap/PNG. **Limit:** CAM is attention, not segmentation, and cannot calculate volume.

### `backend/app/pipeline/urgency.py`
**What/why:** YAML policy ko safe parser se first-match order me evaluate karta hai; Python `eval()` use nahi hota. **Input:** findings, metrics, policy path. **Output:** `Urgency`. **Example:** bleed + shift => CRITICAL. **Limit:** policy thresholds are placeholders and need clinician/mentor review.

### `backend/app/pipeline/report.py` and `slm.py`
**What/why:** User-facing EN/HI/WhatsApp text, findings, numbers, urgency, and disclaimer remain deterministic code/template output. Optional local Ollama is only a bounded gate: it may return JSON `phrase_ids` from a fixed allowlist; free-form clinical text is never accepted. Extra keys, prose, whitespace text, invented numbers, diagnosis/approval/operation/review claims, Hindi claims, and phrase-ID duplicates are rejected. Timeout `SLM_TIMEOUT_SECONDS` is configurable. Mocked regressions cover all supplied unsafe examples. **Limit:** real local-model gate rate is NOT RUN; offline measurement reports fallback reasons but generation time is NOT RUN offline.

### `backend/app/pipeline/aspects.py`
**What/why:** ASPECTS ko honest placeholder rakhta hai. **Input:** volume. **Output:** `score=None`, `estimate - not validated`. **Limit:** no region-labelled ASPECTS model/data exists in P2.

### `backend/app/pipeline/orchestrator.py` and `pipeline/__init__.py`
**What/why:** Public `analyze(files, modality="auto")` function complete flow ko connect karta hai. Note output deterministic template se aata hai; `SLM_ENABLED` ka default `false` hai aur bounded SLM response note text me use nahi hota. **Input:** paths, bytes, or file-like uploads. **Output:** contract-shaped `AnalysisResult`. **Example:** `analyze([upload], modality="MRI")`. **Limit:** real upload with missing weights gets warnings and no fabricated findings; built-in demo data is separate.

### `backend/app/demo/synthetic.py`
**What/why:** UI/API demos ke liye deterministic synthetic volumes banata hai. **Input:** five named demo cases. **Output:** `Volume(source="demo")`. **Limit:** synthetic cases are not patient scans and must never be used for accuracy claims.

### `backend/tests/`
**What/why:** Reader, guard, preprocessing, modules, metrics, midline, CAM, urgency, notes, orchestrator, offline, privacy, demo, and 30/200-slice smoke behavior test karta hai. **Input/output:** pytest fixtures and tiny dummy ONNX models. **Limit:** real P1 weights, real patient scans, and clinical validation are pending.

## Three likely viva questions

1. **Model file missing ho to kya hota hai?** `available()` false hota hai; real upload par warning aati hai and fake probability/urgency/note nahi banti. Built-in synthetic demo ko real validation nahi maana jata.
2. **CAM heatmap ko volume ke liye use kyu nahi karte?** CAM model attention hai, pixel-accurate lesion mask nahi. Volume sirf a real segmentation mask plus known spacing se calculate hota hai.
3. **Offline safety kaise prove hoti hai?** SLM path `OFFLINE=1` par template fallback karta hai; tests `urlopen` ko fail-fast monkeypatch karte hain. Pipeline me upload inference local ONNX Runtime par hota hai.

## P2 Task 7 status — benchmark/write-up/test-log/failure-gallery/checklist
- **Benchmark:** PARTIAL. `backend/benchmarks/benchmark_ct_ich_seg.py` separates preprocessing, ONNX session, and postprocessing; full-pipeline output says segmentation excluded. Real target-CPU/model benchmark is NOT RUN.
- **Write-up:** PARTIAL. This file and `docs/P2_HANDOFF.md` contain only owner-reported or actually-run numbers and label unknowns.
- **Test log:** DONE for the sandbox run in `docs/P2_HANDOFF.md`; full suite result is `60 passed, 2 warnings` from the recorded command.
- **v7 evidence tools:** DONE for compile/help/static checks; real paired DICOM/JPG comparison, real orientation validation, and CQ500 label evaluation are NOT RUN/UNKNOWN. Docker runtime isolation is UNKNOWN.
- **Failure gallery:** NOT RUN; `docs/P2_FAILURE_GALLERY_TEMPLATE.md` remains a template and contains no patient data or failure rate.
- **Checklist:** UPDATED in `docs/10_PROGRESS_CHECKLIST.md`; real-model, real-DICOM, SLM local-model rate, and CQ500 midline evaluation remain NOT RUN.
