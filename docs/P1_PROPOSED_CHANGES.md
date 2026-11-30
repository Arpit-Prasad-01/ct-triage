# Proposed P1 registry and checklist changes

The registry changes in this patch are applied; the evidence notes below are retained.

## Proposed `shared/findings_registry.json` changes

### `ct_ich_seg`
Apply: change status from `screening` to `demo-only`. Internal test mean Dice was 0.493 on 12 scans (target 0.70) and CT-108 was almost completely missed. A small or empty mask must not rule out a bleed or lower urgency. The registry dataset list (`hemorica`, `physionet_ct_ich`, `instance22`, `bhx`) does not match the training data recorded in the card (`seg_cq500_zenodo_8063221`). Evidence: `models/ct_ich_seg.model_card.json`.

### ICH subtypes
The six ICH classifier entries are now `screening`, not `validated`. `models/cq500_metrics.json` records external CQ500 results for all six classes; the table is documented in `docs/P1_EXPLAINED.md`. The result uses Kaggle evaluation preprocessing, while the pipeline resize is different. Low specificity is why the screening badge is honest.

### `mri_tumor`
Keep it screening or demo only and show the test/train overlap recorded in `models/mri_tumor.model_card.json`.

### `ct_tumor`
Keep the existing `screening` registry entry only as reserved scope; CT tumor is **not done** because no training data was available. Evidence: `docs/P1_SKIPPED.md` and the existing `ml/DATA_CARD.md` section “Not used / not accessed”.

### Bonus modules
Dementia is **demo-only**; MS and PHE are **skipped**.

### `ct_multidisease`
Keep this as `screening` or `demo-only`, according to the registry owner’s choice, and add the exact leakage limitation from `models/ct_multidisease.model_card.json`: the re-split used aHash distance `<= 2`; train is 5,000 files / 2,303 groups, val is 750 / 331 groups, and test is 750 / 330 groups. The 330-group figure is TEST only and no group crosses splits. The 750 test images had train matches of 405 at `<=4`, 560 at `<=6`, and 656 at `<=10`. Patient ID is unavailable, so patient-level leakage cannot be ruled out, and effective test n is about 330, not 750. Evidence: `models/ct_multidisease.model_card.json`, `ml/DATA_CARD.md`, and `ml/nv_resplit.py`.

Suggested latency note: “ct_multidisease is approximately 29 ms per 30 slices, FP32 model inference only; full pipeline is not included. INT8 was slower and its accuracy was not checked.” Evidence: the `ct_multidisease.fp32.30_slices` entry in `models/latency_table.json` and the model card.

## Checklist and evidence boundary

`docs/10_PROGRESS_CHECKLIST.md` P1 lines retain the evidence boundary. `shared/findings_registry.json` is updated; `shared/mock/*` is unchanged.
