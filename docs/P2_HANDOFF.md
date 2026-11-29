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
- `note.generator` is `template` unless an optional valid local SLM response passes checks.
- `warnings` must be shown in the UI.

## Error codes

The input guard uses the contract codes: `NOT_DICOM`, `NOT_HEAD`, `UNSUPPORTED_MODALITY`, `TOO_FEW_SLICES`, `TOO_LARGE`, and `CORRUPT_FILE`. Model loading/inference failures use `MODEL_ERROR`. Error JSON is:

```json
{"error": {"code": "NOT_HEAD", "message": "..."}}
```

## Environment settings

- `DEMO_MODE=auto|on|off` (P2 does not turn missing real-upload weights into fake results)
- `OFFLINE=1` disables the optional SLM network path
- `SLM_ENABLED=0|1`, `SLM_MODEL=qwen2.5:3b`, `OLLAMA_HOST=http://127.0.0.1:11434`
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

These files are git-ignored/not committed. The ONNX contract requires input `images` with `(N,3,224,224)` and outputs `logits` plus `features` for CAM. The current tests use tiny dummy ONNX models created inside pytest; real-model testing is still pending.

## Demo cases

`app.demo.synthetic.synthetic_volume()` supports `ct_subdural`, `ct_midline`, `ct_normal`, `ct_multi`, and `mri_tumor`. These are deterministic synthetic volumes and contain no patient data. P3 may expose them behind `/api/v1/demo/{demo_case}`. Do not mix synthetic output with real-upload metrics or clinical claims.

## What works

DICOM sorting/HU conversion, ZIP/image/NIfTI reading, metadata privacy filtering, upload guards, CT windows, MRI percentile preprocessing, registry-driven dummy ONNX inference, ICH max aggregation, spacing-aware metric calculations, heuristic midline flag, CAM PNG generation, safe YAML urgency rules, bilingual template note, optional SLM fallback, ASPECTS placeholder, end-to-end `analyze()`, synthetic demo volumes, and unit/safety smoke tests.

## What is pending or not claimed

Real P1 ONNX/CAM files are absent, so real-model inference is pending. `ct_ich_seg` is unavailable and volume is not produced. Multidisease DICOM window equivalence is explicitly unverified. MRI tumor is screening/demo only according to P1 status. Midline is a non-validated heuristic. ASPECTS is not validated. The SLM valid-JSON rate is not measured. A real failure gallery is pending because no anonymised real cases were supplied. Full pipeline latency must be measured on the target CPU; model-only P1 latency must not be reused as full-pipeline latency.

## Current test log

Latest local run, verbatim:

```text
pytest -q
.............................                                            [100%]
29 passed, 2 warnings in 1.42s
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

No clinical metric was generated by P2. Real model testing, SLM valid-rate measurement, and the real-case failure gallery remain pending.
