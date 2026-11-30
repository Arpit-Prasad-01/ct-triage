# Proposed P1 registry and checklist changes

The registry part of this file is a proposal only. `shared/` was not edited.

## Proposed `shared/findings_registry.json` changes

### `ct_ich_seg`
Proposal for the team: change status from `screening` to `demo-only`. Internal test mean Dice was 0.493 on 12 scans (target 0.70) and CT-108 was almost completely missed. A small or empty mask must not rule out a bleed or lower urgency. The registry dataset list (`hemorica`, `physionet_ct_ich`, `instance22`, `bhx`) does not match the training data recorded in the card (`seg_cq500_zenodo_8063221`). Evidence: `models/ct_ich_seg.model_card.json`.

### ICH subtypes
The five ICH subtype entries are marked `validated`. The registry definition asks for held-out and external metrics, but `models/ct_ich_cls.model_card.json` records an external result only for `any`. Team to check the evidence or change the badge.

### `mri_tumor`
Keep it screening or demo only and show the test/train overlap recorded in `models/mri_tumor.model_card.json`.

### `ct_tumor`
Keep the existing `screening` registry entry only if the team wants to reserve the scope. Add a note that it is skipped because no training data was available. Evidence: `docs/P1_SKIPPED.md` and the existing `ml/DATA_CARD.md` section “Not used / not accessed”.

### Bonus modules
Do not promote dementia, MS, or PHE. Keep their current status until the team confirms data access, licensing, and ownership. Evidence: `docs/P1_SKIPPED.md`.

### `ct_multidisease`
Keep this as `screening` or `demo-only`, according to the registry owner’s choice, and add the exact leakage limitation from `models/ct_multidisease.model_card.json`: the re-split used aHash distance `<= 2`; train is 5,000 files / 2,303 groups, val is 750 / 331 groups, and test is 750 / 330 groups. The 330-group figure is TEST only and no group crosses splits. The 750 test images had train matches of 405 at `<=4`, 560 at `<=6`, and 656 at `<=10`. Patient ID is unavailable, so patient-level leakage cannot be ruled out, and effective test n is about 330, not 750. Evidence: `models/ct_multidisease.model_card.json`, `ml/DATA_CARD.md`, and `ml/nv_resplit.py`.

Suggested latency note: “ct_multidisease is approximately 29 ms per 30 slices, FP32 model inference only; full pipeline is not included. INT8 was slower and its accuracy was not checked.” Evidence: the `ct_multidisease.fp32.30_slices` entry in `models/latency_table.json` and the model card.

## Checklist and evidence boundary

`docs/10_PROGRESS_CHECKLIST.md` P1 lines were updated separately. `shared/` was not edited; all registry changes above are proposals awaiting team decision.
