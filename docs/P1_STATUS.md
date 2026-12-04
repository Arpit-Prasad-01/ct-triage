# P1 status — evidence inventory

Status is split between repository evidence and facts reported by the owner. Owner-reported values are not independently verified in this repository.

| P1 item | Status | Evidence / note |
|---|---|---|
| Segmentation data preparation | DONE | `ml/prepare_seg_data.py` ka code ready hai; real data execution yahan **NOT TESTED**. |
| NeuroVision re-split safety and preparation | DONE | `ml/nv_resplit.py` ka code ready hai; real data execution yahan **NOT TESTED**. Windows symlink behavior bhi NOT TESTED hai. |
| `ct_ich_seg` training/evaluation/export code | DONE | `ml/train_ich_seg.py`, `ml/eval_ich_seg.py`, `ml/export_ich_seg_onnx.py`; training fix commit `852cb3d`. |
| `ct_ich_seg` model card | DONE | `models/ct_ich_seg.model_card.json` (commit `ec9b3d3`). Model weights are intentionally not in git. |
| ICH registry badge | DONE | Six ICH classifier entries are `screening`; `ct_ich_seg` is `demo-only` in both registry files. |
| Segmentation split | OWNER-REPORTED | Train/VAL/TEST = 33/6/12 scans; 40 epochs. Source: owner-reported local run, repo mein independently verified nahi. |
| Segmentation threshold | OWNER-REPORTED | Threshold `0.80`, VAL par selected; `0.2–0.8` grid ka upper edge. Source: owner-reported local run. |
| Segmentation VAL result | OWNER-REPORTED | VAL mean Dice `0.682`; repo mein independently verified nahi. |
| Segmentation TEST result | OWNER-REPORTED | TEST n=12: mean Dice `0.493`, mean volume error `51.71 cm3`; repo mein independently verified nahi. |
| CT-108 secondary result | OWNER-REPORTED | CT-108 ke bina n=11: Dice `0.538`, error `11.78 cm3`; CT-108 predicted `2.5` vs actual `493.4 cm3`, reason unknown. |
| ONNX parity | OWNER-REPORTED | Random input parity batch 1, 2, 5, 30 pass; input `256x256`; repo mein independently rerun nahi. |
| Segmentation latency | MEASURED (P2, 2 Dec) | CQ500-CT-1, first 30 slices, CPU, 3 repeats, median: preprocess 163.7 ms + model run 1410.0 ms + postprocess 17.5 ms = ~1591 ms (sum computed by hand). 500 ms target MISSED for seg. 200 slices and full pipeline NOT RUN (seg not integrated in analyze()). |
| Segmentation claim | DONE | Owner-reported limitation: **EXPERIMENTAL / DEMO ONLY**. Small/empty mask bleed rule out ya urgency kam karne ke liye use nahi hoga. |
| ICH classifier | DONE | `models/ct_ich_cls.model_card.json`, `ml/eval_external_cq500.py`; classifier thresholds unchanged. |
| NeuroVision / CT multidisease model | DONE | `models/ct_multidisease.model_card.json`, `models/nv_resplit_manifest.json`; screening/demo limitation remains. |
| MRI tumor model | DONE | `models/mri_tumor.model_card.json`, `ml/train_mri_tumor.py`; heavy test/train overlap recorded in card; screening/demo only. |
| CT tumor model | SKIPPED (NO DATA) | IEEE DataPort was not accessed; no training/data/model evidence exists in this repository scope. |
| INT8 | NOT USED FOR REPORTED RESULTS | Model cards set `int8: false`. The latency table contains INT8 timing from random calibration only; INT8 accuracy was not checked. Reported results use FP32. |
| Dementia | DEMO-ONLY | |
| MS | SKIPPED | |
| PHE | SKIPPED | |

Segmentation metrics are recorded in `models/ct_ich_seg.model_card.json`. They come from the owner run and were not rerun for these docs. The card's 0.4927844448526311 test mean Dice is treated as owner-reported evidence, not independently reproduced here.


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
