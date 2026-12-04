# P1 ML close — evidence report

This report is limited to repository evidence. Raw datasets, DICOM files, model weights, and training logs are not present in this checkout. No retraining was run.

## A) Findings

1. **Registry dataset mismatches found.** The six `ct_ich_cls` findings listed `tbi_hemoct`, but the model card and training script show RSNA training with CQ500 external evaluation; TBI-HemoCT is documented as not downloaded. `ct_ich_seg` listed four candidate mask datasets, while the model card and preparation code identify Seg-CQ500 / Zenodo 8063221. The trained `ct_multidisease` model uses NeuroVision-CT only, and the trained MRI tumor model uses Mendeley MRI tumor only; their registry entries also contained un-used candidate datasets.
2. **INT8 is not used for reported results.** All four checked model cards set `int8: false`. `models/latency_table.json` contains INT8 timings generated with random calibration and explicitly says accuracy was not validated. The reported model metrics are FP32 results.
3. **CT tumor is skipped (no data).** No CT tumor training script, checkpoint, ONNX file, metric JSON, or accessed IEEE DataPort data was found. The registry keeps the UI-compatible `demo-only` status and adds an explicit skipped/no-data note.
4. **Segmentation evidence is limited.** The card records test mean Dice `0.4927844448526311` on 12 scans, selected threshold `0.8`, and split `33/6/12` as owner-run evidence. The repository does not independently reproduce the run. The available P2 note reports approximately `1591 ms` for the first 30 segmentation slices on CPU; this is not a full-series benchmark and misses the `500 ms` target.
5. **EDA cannot run on local data in this checkout.** No RSNA CSV/DICOM, NeuroVision images, MRI images, or Seg-CQ500 NPZ files were found. `ml/eda_report.py` therefore prints `NOT AVAILABLE` and creates no data-derived PNGs until paths are supplied.

## B) Diffs per task

### 1. Registry/docs dataset corrections

- Added canonical dataset key `seg_cq500_zenodo_8063221` with Zenodo 8063221, CC BY 4.0, 51 scans, and the working 33/6/12 split.
- Removed `tbi_hemoct` from all six ICH classifier finding entries. The dataset remains in the inventory, explicitly marked as not used in the current evidence.
- Changed `ct_ich_seg.datasets` from candidate mask datasets to `seg_cq500_zenodo_8063221`.
- Changed the trained NeuroVision findings to `neurovision_ct` only.
- Changed the trained MRI tumor finding to `mendeley_mri_tumor` only.
- Kept CT tumor `demo-only` and added `Skipped (no data)`; no model or metric was added.
- Updated `docs/02_SCOPE_COVERAGE_DATA.md`, `docs/P1_STATUS.md`, `docs/P1_SKIPPED.md`, and `docs/P1_EXPLAINED.md` with the evidence boundary and dataset/latency corrections.
- Updated `ml/export_ich_seg_onnx.py` so newly generated segmentation cards use the canonical registry key.

### 2. INT8

- Existing model cards already correctly had `"int8": false`; no false INT8 claim was added.
- Documentation now states that reported metrics use FP32 and that the INT8 latency numbers came from random calibration with accuracy unchecked.

### 3. CT tumor

- Registry and P1 status now say `SKIPPED (NO DATA)` / `Skipped (no data)`.
- No fabricated metrics, model card, checkpoint, or data entry was created.

### 4. EDA

- Added [`ml/eda_report.py`](/home/ubuntu/cttriage/ml/eda_report.py).
- Its RSNA mode accepts `--rsna-base` and renders a real DICOM sample grid with one selected sample per available class. Its NeuroVision split chart uses `models/nv_resplit_manifest.json`, matching the split used for training rather than the source folder split.
- It supports RSNA split CSVs, NeuroVision folder data, MRI folder data, and Seg-CQ500 NPZ data.
- It writes class-count, sample-grid, and split-size PNGs only when actual input files exist.
- With missing inputs it prints `NOT AVAILABLE` and does not create placeholder medical figures.

### 5. Model comparison

- Added the evidence-only comparison table below. It uses model cards and saved JSON artifacts only.

### 6. Model-card/report mismatches retained for review

- `ct_ich_seg.model_card.json` has `latency_ms_per_slice_cpu: null`, while the P1/P2 documentation contains a first-30-slice CPU note of roughly `1591 ms`. This was reported, not silently inserted into the per-slice card field, because the scopes are not identical and a full-series benchmark is not available.
- `docs/02_SCOPE_COVERAGE_DATA.md` and `docs/P1_EXPLAINED.md` use shorthand `0.882` for the exact CQ500 artifact value `0.8819333802660343`; the exact artifact value is preserved in this report/table.
- Existing prose uses shorthand `0.493` for the exact segmentation card value `0.4927844448526311`; no metric was changed.
- ICH and multidisease model-card latency values are model-inference-only per-slice values, not the full pipeline latency range documented elsewhere.

## C) Comparison table — models actually trained

| Model | Dataset | Split | Metric | Value | Internal/external | Notes |
|---|---|---|---|---:|---|---|
| `ct_ich_cls` | RSNA 2019 | train/val/test; internal artifact test `n=5285` slice-level | any-ICH AUC | `0.962305415368519` | internal | Threshold chosen on validation; slice-level result. |
| `ct_ich_cls` | CQ500 | external study-level; `n=471`; max aggregation | any-ICH AUC | `0.8819333802660343` | external (CQ500) | Below the `0.90` target; specificity `0.19708029197080293`. |
| `ct_ich_seg` | Seg-CQ500 / Zenodo 8063221 | 33 train / 6 val / 12 test scans | mean Dice | `0.4927844448526311` | internal split | Owner-run card evidence; threshold `0.8` selected on validation; demo-only. |
| `ct_multidisease` | NeuroVision-CT | 5,000 train / 750 val / 750 test images; 2,303/331/330 groups | accuracy | `0.988` | internal | Patient IDs unavailable; near-duplicate leakage remains possible; effective test group count is about 330. |
| `ct_multidisease` | NeuroVision-CT | same split | macro one-vs-rest AUC | `0.9993444444444444` | internal | Screening/demo limitation remains; no external CQ500 metric. |
| `mri_tumor` | Mendeley Brain Tumor MRI v5 | 9,650 train / 2,414 test images; validation grouped from train | accuracy | `0.9552609776304888` | internal | Test/train overlap recorded in card; not evidence on new data. |
| `mri_tumor` | Mendeley Brain Tumor MRI v5 | same split | macro one-vs-rest AUC | `0.9956796126241365` | internal | Same overlap limitation; no external CQ500 metric. |

Latency evidence is separate from accuracy: FP32 `ct_multidisease` model-only median is `28.9 ms` for 30 slices; the model card reports `0.96 ms/slice`. The first-30-slice segmentation CPU note is roughly `1591 ms`. Full pipeline latency is not established by the model-only table.

## D) UNKNOWN / NOT RUN

- Raw RSNA, CQ500, TBI-HemoCT, NeuroVision, MRI, and Seg-CQ500 data are not in the repository.
- NeuroVision and RSNA EDA generated. MRI and Seg-CQ500 EDA remain NOT RUN.
- No CT tumor training or evaluation was run; IEEE DataPort was not accessed.
- INT8 accuracy/parity against FP32 was not evaluated. INT8 timing used random calibration only.
- Segmentation real-data preparation, training, and evaluation were not independently rerun from this checkout.
- Segmentation full-series latency and end-to-end latency are not measured here.
- Segmentation `zooms` axis order is not verified; only the product is used for the volume calculation.
- External evaluation for `ct_multidisease` and `mri_tumor` is `NOT MEASURED`.
- Patient-level leakage cannot be ruled out for NeuroVision or MRI because patient identifiers are unavailable.
- No additional metrics were inferred from class counts, split sizes, code, or model-card prose.

## E) Questions for the team

1. Should the owner-reported segmentation card metrics remain in the model card, or should they be moved to an explicitly owner-reported results file until independently rerun?
2. Should the P2 first-30-slice segmentation timing be added to the segmentation card with a clearly different scope from model-only latency?
3. Is the final registry policy to retain un-used candidate datasets on findings, or should findings list only datasets actually used by the current model?
4. If CT tumor is revisited, which licensed dataset and access approval should be the source of truth?


## Final local verification - 5 December 2026

- ONNX model loading: 7 PASS, 0 FAIL.
- Synthetic-input inference: 7 PASS, 0 FAIL.
- All model outputs contained finite values.
- NeuroVision EDA completed using 6500 images.
- Three EDA graphs generated in docs/eda.
- RSNA EDA completed (class counts and split sizes). MRI and Seg-CQ500 EDA: NOT RUN.
- INT8 accuracy: NOT VALIDATED.
- No retraining performed.

### CPU inference benchmark

| Model | Median latency (ms) |
|---|---:|
| ICH FP32 | 2.09 |
| ICH INT8 | 1.54 |
| Segmentation FP32 | 48.91 |
| Multidisease FP32 | 2.49 |
| Multidisease INT8 | 2.59 |
| MRI FP32 | 2.68 |
| MRI INT8 | 2.77 |

Benchmark: single synthetic image, one warm-up,
five timed runs, CPUExecutionProvider.

These results verify runtime functionality only,
not clinical accuracy or full-study latency.

Previously recorded accuracy metrics and limitations
remain unchanged.
