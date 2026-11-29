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

### `backend/app/modules/base.py`
**What/why:** ONNX Runtime adapter, sigmoid/softmax, study aggregation, model-card version, and registry metadata common code me rakhta hai. **Input:** `Volume` and model path. **Output:** `Finding[]`. **Example:** ICH logits use sigmoid; multidisease logits use softmax. **Limit:** real weights are not in git; missing model raises `MODEL_ERROR` instead of inventing a scan result.

### `backend/app/modules/ct_ich_cls.py`, `ct_multidisease.py`, `mri_tumor.py`
**What/why:** Each model group ka exact class order and modality define karta hai. **Input:** matching CT/MRI volume. **Output:** findings with probability, status, and no fake demo values for real upload. **Example:** `ct_ich_cls` uses `AGG=max` as required by P1 status. **Limit:** real-model testing is pending because `.onnx` and `.cam.npy` are not in git.

### `backend/app/modules/registry.py` and `modules/__init__.py`
**What/why:** Modules ko name se discover karta hai and availability/version summary deta hai. **Input:** models directory. **Output:** registry or health-style summary. **Example:** `ct_ich_cls: {available: false, version: unavailable}`. **Limit:** only the three P1-backed classification groups are wired; segmentation remains unavailable.

### `backend/app/pipeline/metrics.py`
**What/why:** Numeric facts code se calculate karta hai. **Input:** optional boolean mask, spacing, findings. **Output:** bleed flag, subtype probabilities, slice range, volume. **Example:** 8 voxels at 2x2x2 mm = 0.064 cm3. **Limit:** no mask or unknown spacing means volume `None`; attention heatmaps are never used as masks.

### `backend/app/pipeline/midline.py`
**What/why:** Transparent classical heuristic se possible lateral shift ka flag/estimate deta hai. **Input:** volume and spacing. **Output:** flag, millimetres, `heuristic estimate` label. **Example:** synthetic bright region shifted right produces a positive flag. **Limit:** no validation claim; uniform/unreliable input returns `None`.

### `backend/app/pipeline/explain.py`
**What/why:** Contract ke CAM formula se feature maps + `.cam.npy` classifier weights se attention heatmap and PNG overlay banata hai. **Input:** features, weights, image. **Output:** normalized heatmap/PNG. **Limit:** CAM is attention, not segmentation, and cannot calculate volume.

### `backend/app/pipeline/urgency.py`
**What/why:** YAML policy ko safe parser se first-match order me evaluate karta hai; Python `eval()` use nahi hota. **Input:** findings, metrics, policy path. **Output:** `Urgency`. **Example:** bleed + shift => CRITICAL. **Limit:** policy thresholds are placeholders and need clinician/mentor review.

### `backend/app/pipeline/report.py` and `slm.py`
**What/why:** Pehle deterministic English/Hindi/WhatsApp template note banata hai. Optional local Ollama JSON ko schema/length/numeric-preservation checks ke baad hi accept karta hai. **Input:** findings, metrics, urgency, settings. **Output:** `Note`; invalid/unavailable SLM => template fallback. **Limit:** valid-rate target is not measured yet; no external SLM call is made with `OFFLINE=1`.

### `backend/app/pipeline/aspects.py`
**What/why:** ASPECTS ko honest placeholder rakhta hai. **Input:** volume. **Output:** `score=None`, `estimate - not validated`. **Limit:** no region-labelled ASPECTS model/data exists in P2.

### `backend/app/pipeline/orchestrator.py` and `pipeline/__init__.py`
**What/why:** Public `analyze(files, modality="auto")` function complete flow ko connect karta hai. **Input:** paths, bytes, or file-like uploads. **Output:** contract-shaped `AnalysisResult`. **Example:** `analyze([upload], modality="MRI")`. **Limit:** real upload with missing weights gets warnings and no fabricated findings; built-in demo data is separate.

### `backend/app/demo/synthetic.py`
**What/why:** UI/API demos ke liye deterministic synthetic volumes banata hai. **Input:** five named demo cases. **Output:** `Volume(source="demo")`. **Limit:** synthetic cases are not patient scans and must never be used for accuracy claims.

### `backend/tests/`
**What/why:** Reader, guard, preprocessing, modules, metrics, midline, CAM, urgency, notes, orchestrator, offline, privacy, demo, and 30/200-slice smoke behavior test karta hai. **Input/output:** pytest fixtures and tiny dummy ONNX models. **Limit:** real P1 weights, real patient scans, and clinical validation are pending.

## Three likely viva questions

1. **Model file missing ho to kya hota hai?** `available()` false hota hai; real upload par warning aati hai and fake probability/urgency/note nahi banti. Built-in synthetic demo ko real validation nahi maana jata.
2. **CAM heatmap ko volume ke liye use kyu nahi karte?** CAM model attention hai, pixel-accurate lesion mask nahi. Volume sirf a real segmentation mask plus known spacing se calculate hota hai.
3. **Offline safety kaise prove hoti hai?** SLM path `OFFLINE=1` par template fallback karta hai; tests `urlopen` ko fail-fast monkeypatch karte hain. Pipeline me upload inference local ONNX Runtime par hota hai.
