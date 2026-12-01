# P2 Handoff to P3

## Install and run

From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
pytest -q
```

P2 is CPU/offline-first. Use `OFFLINE=1` when network access must be prohibited. No model, dataset, patient file, or secret belongs in Git.

## Public call

P3 should call the one public function:

```python
from app.pipeline import analyze

result = analyze(files, modality="auto")
json_result = result.to_json_dict()
```

`files` may be a list of filesystem paths, file-like upload objects, or bytes. `modality` is `auto`, `CT`, or `MRI`. For an API endpoint, catch `PipelineError` and return `error.to_dict()` with its `status_code`.

Example with a Streamlit upload:

```python
result = analyze(uploaded_files, modality="auto")
st.session_state["analysis"] = result.to_json_dict()
```

## Output shape

The result follows `docs/API_CONTRACT.md`: `case_id`, `modality`, `series`, `findings`, `metrics`, `urgency`, `note`, `model_versions`, `latency_ms`, `demo_mode`, `disclaimer`, `created_at`, and `warnings`.

With no real weights installed, a real upload intentionally returns no fabricated findings and includes warnings such as `ct_ich_cls: module not available`. This is different from a built-in synthetic demo. `NORMAL` wording says “not a clearance”.

Important current fields:

- `series.spacing_mm` is `[dz, dy, dx]`; unknown values are `null`.
- `metrics.estimated_volume_cm3` is `null` unless a real segmentation mask and complete spacing exist.
- `metrics.midline_shift_mm_estimate` is a heuristic estimate only.
- `metrics.aspects_estimate` is always `{score: null, label: "estimate - not validated"}`.
- `note.generator` is always `template`; SLM output is only a bounded phrase-ID gate and is never used as note text. `SLM_ENABLED` defaults to `0` (off).
- `warnings` must be shown in the UI.

Urgency safety boundary for multidisease: `ct_infarct`, `ct_fracture`, and
`ct_hydrocephalus` are `REVIEW` rather than `URGENT` when the existing warning
`ct_multidisease: DICOM window is not verified` is present. The DICOM path is
raw HU/255 while the model was trained on JPG grayscale/255, so this change
does not guess or alter a window. ICH rules remain ahead of these branches:
`ct_ich_any` remains `URGENT`, and its existing `CRITICAL` conditions remain
unchanged. Without the warning, the existing multidisease urgency rules are
unchanged. The warning is passed internally to `evaluate_urgency`; the API
contract shape is unchanged.

## Error codes

The input guard uses the contract codes: `NOT_DICOM`, `NOT_HEAD`, `UNSUPPORTED_MODALITY`, `TOO_FEW_SLICES`, `TOO_LARGE`, and `CORRUPT_FILE`. Model loading/inference failures use `MODEL_ERROR`. Error JSON is:

```json
{"error": {"code": "NOT_HEAD", "message": "..."}}
```

## Environment settings

- `DEMO_MODE=auto|on|off` (P2 does not turn missing real-upload weights into fake results)
- `OFFLINE=1` disables the optional SLM network path
- `SLM_ENABLED=0|1`, `SLM_MODEL=qwen2.5:3b`, `OLLAMA_HOST=http://127.0.0.1:11434`, `SLM_TIMEOUT_SECONDS=5`
- `DATA_DIR=./data_store`, `MODELS_DIR=./models`, `SHARED_DIR=...`
- `AGG=max|topk_mean` (ICH adapter is fixed to required `max`)
- `MAX_UPLOAD_MB`, `MIN_CT_SLICES`, `MIDLINE_THRESHOLD_MM`

## Model placement

P1 model files go in the configured models directory, normally `models/`:

```text
models/ct_ich_cls.onnx
models/ct_ich_cls.cam.npy
models/ct_ich_cls.model_card.json
models/ct_multidisease.onnx
models/ct_multidisease.cam.npy
models/ct_multidisease.model_card.json
models/mri_tumor.onnx
models/mri_tumor.cam.npy
models/mri_tumor.model_card.json
```

The real ONNX/CAM weight files are git-ignored/not committed. The existing classification model-card JSON files are tracked; this was verified with `git ls-files models/*.model_card.json` at the P2 base. The ONNX contract requires input `images` with `(N,3,224,224)` and outputs `logits` plus `features` for CAM. The current tests use tiny dummy ONNX models created inside pytest; real-model testing is still pending.

`backend/app/modules/ct_ich_seg.py` is a standalone segmentation adapter. It reports unavailable when `models/ct_ich_seg.onnx` is absent, converts raw HU with the P1 windows/antialias-256/uint8-rounding/training-normalization path exactly once, sends `(N,3,256,256)` to ONNX, resizes logits to caller-provided `native_size` with bilinear `align_corners=False`, and thresholds at `0.80`. Its status/result carries an `experimental/demo-only` warning: a small or empty mask must not rule out bleed or lower urgency. It does not calculate volume. The synthetic contract test is `backend/tests/test_ct_ich_seg.py`; the real checkpoint remains unavailable.

For separate 30/200-slice preprocessing, `session.run`, and postprocessing timing, use `backend/benchmarks/benchmark_ct_ich_seg.py`. Its optional full-pipeline timing explicitly says segmentation is excluded because registry/`analyze()` integration is not implemented. For a full synthetic-HU comparison of P1 source-cell preparation against the unchanged P2 pipeline preprocessing, use `ml/compare_seg_preprocessing.py` with an operator-supplied NPY path.

The training fix `852cb3d` and segmentation card `ec9b3d3` are on branch `origin/p1-docs-final` and are not yet merged into this P2 branch. Owner-reported results are: 33/6/12 scans, 40 epochs, VAL-selected threshold `0.80`, VAL mean Dice `0.682`, TEST n=12 mean Dice `0.493`, mean volume error `51.71 cm3`; without CT-108 n=11 Dice `0.538`, error `11.78 cm3`; CT-108 predicted `2.5` versus actual `493.4 cm3`, cause unknown. Random-input parity batches 1/2/5/30 reportedly passed. Segmentation latency was not measured. These facts are owner-reported, not independently verified here.

Future integration plan, not implemented: calculate volume only from a real mask and complete `[dz, dy, dx]` spacing using `mask.sum() * dz * dy * dx / 1000`; otherwise keep volume `null`. Do not let a small/empty segmentation mask reduce urgency; keep the ICH classifier/urgency path authoritative and expose the experimental warning.

Orientation finding: P1 NIfTI preparation uses LAS axial conversion (`transpose(2,1,0)[:,::-1,:]`). P2 DICOM reading sorts by z position/InstanceNumber and does not use `ImageOrientationPatient` to reorient pixels. Whether DICOM orientation matches the training LAS axial view is **MISSING from code evidence**; no integration claim is made.

## Demo cases

`app.demo.synthetic.synthetic_volume()` supports `ct_subdural`, `ct_midline`, `ct_normal`, `ct_multi`, and `mri_tumor`. These are deterministic synthetic volumes and contain no patient data. P3 may expose them behind `/api/v1/demo/{demo_case}`. Do not mix synthetic output with real-upload metrics or clinical claims.

## What works

DICOM sorting/HU conversion, ZIP/image/NIfTI reading, metadata privacy filtering, upload guards, CT windows, MRI percentile preprocessing, registry-driven dummy ONNX inference, ICH max aggregation, spacing-aware metric calculations, heuristic midline flag, CAM PNG generation, safe YAML urgency rules, bilingual template note, optional SLM fallback, ASPECTS placeholder, end-to-end `analyze()`, synthetic demo volumes, and unit/safety smoke tests.

## What is pending or not claimed

Real P1 ONNX/CAM files are absent, so real-model inference is pending. `ct_ich_seg` is unavailable and volume is not produced. Multidisease DICOM-vs-training input-domain equivalence is explicitly UNKNOWN: current DICOM path uses raw HU/255 without a window, so 40 HU -> 0.156863 and 70 HU -> 0.274510 before normalization, while training source is JPG grayscale/255. Behavior was not changed; owner must choose to keep it unverified or skip DICOM for this module. MRI tumor is screening/demo only according to P1 status. Midline is a non-validated heuristic. ASPECTS is not validated. Strict bounded-SLM mocked tests passed; free-form prose is never accepted and final text remains template-generated. Real local-model bounded-gate rate is NOT RUN. `backend/scripts/measure_slm.py` reports timeout/connection/bad_json/schema/validator reasons; offline generation time is NOT RUN. A real failure gallery is pending because no anonymised real cases were supplied. Full pipeline latency must be measured on the target CPU; model-only P1 latency must not be reused as full-pipeline latency.

## Current test log

Latest sandbox run, verbatim (v7):

```text
pytest -q backend/tests
..........................................................               [100%]
60 passed, 2 warnings in 3.79s
```

The two warnings are pydicom deprecation warnings for `write_like_original` in the test DICOM fixture. Shared mock validation also ran successfully:

```text
ok ct_multi.json
ok ct_normal.json
ok ct_subdural.json
ok ct_subdural_prior1.json
ok ct_subdural_prior2.json
ok mri_tumor.json
all valid
```

Full-pipeline smoke timing on the sandbox CPU (`aarch64`, empty model directory, synthetic MRI PNG slices; therefore not a real-model latency claim): 30 slices = `6.95 ms` wall time (`result.latency_ms.total=6.48 ms`); 200 slices = `19.05 ms` wall time (`result.latency_ms.total=18.51 ms`).

Synthetic benchmark tool check (not real validation; one temporary PNG repeated to reach requested counts):
```text
python backend/benchmarks/benchmark_analyze.py --files /tmp/p2_synthetic.png --modality MRI --warmup 1 --repeats 2
30 slices: median 6.808287500462029 ms, min 6.739217000358622 ms, max 6.877358000565437 ms, repeated_slices=true
200 slices: median 23.080843499883485 ms, min 22.859708000396495 ms, max 23.301978999370476 ms, repeated_slices=true
segmentation: excluded from analyze(); no registry/analyze() integration
```
Real DICOM/model benchmark: **NOT RUN**.

### v7 evidence tooling

- `backend/scripts/compare_multidisease_preprocessing.py` compares the unchanged DICOM raw HU/255 path against the training JPG grayscale/255 path per paired ordinal slice, with optional existing-model score differences. Equivalence remains **UNKNOWN**; real paired data is **NOT RUN**.
- `backend/scripts/check_seg_orientation.py` lists shape-compatible flip/transpose candidates for one DICOM and one 3-D mask. A reference landmark is required to resolve orientation; real DICOM+segmentation validation is **NOT RUN**.
- `backend/scripts/describe_midline_labels.py` describes CSV/JSON container shape and coarse types without printing values; CQ500 label schema/evaluation remains **UNKNOWN/NOT RUN**.
- `backend/scripts/check_docker_offline.py` performed static compose checks. Runtime build, network egress, and host egress remain **UNKNOWN/NOT RUN**.

No clinical metric was generated by P2. Real model testing, labelled CQ500 pipeline comparison, full 30/200-slice analyze benchmark, local SLM gate-rate measurement, and the real-case failure gallery remain NOT RUN.
