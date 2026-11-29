# Proposed P1 registry and checklist changes

This file is a proposal only. `shared/` and `docs/10_PROGRESS_CHECKLIST.md` were not edited.

## Proposed `shared/findings_registry.json` changes

### `ct_ich_seg`
Keep the existing `screening` status, but add a note that the segmentation implementation is now present while real training, test Dice, and model availability are pending. Evidence: `ml/train_ich_seg.py`, `ml/eval_ich_seg.py`, `ml/export_ich_seg_onnx.py`, and commit `961b70c` for the initial segmentation pipeline; current `p1-finish` changes add export fallback and reporting but do not contain real weights or metrics.

Suggested note:

```json
"notes": "Pipeline and export code exist; real Seg-CQ500 training/test metrics and model files are pending. Volume uses product(zooms)/1000 because zoom axis order is not verified."
```

### `ct_tumor`
Keep the existing `screening` registry entry only if the team wants to reserve the scope. Add a note that it is skipped because no training data was available. Evidence: `docs/P1_SKIPPED.md` and the existing `ml/DATA_CARD.md` section “Not used / not accessed”.

### Bonus modules
Do not promote dementia, MS, or PHE. Keep their current status until the team confirms data access, licensing, and ownership. Evidence: `docs/P1_SKIPPED.md`.

### `ct_multidisease`
Keep this as `screening` or `demo-only`, according to the registry owner’s choice, and add the exact leakage limitation from `models/ct_multidisease.model_card.json`: the re-split used aHash distance `<= 2`; train is 5,000 files / 2,303 groups, val is 750 / 331 groups, and test is 750 / 330 groups. The 330-group figure is TEST only and no group crosses splits. The 750 test images had train matches of 405 at `<=4`, 560 at `<=6`, and 656 at `<=10`. Patient ID is unavailable, so patient-level leakage cannot be ruled out, and effective test n is about 330, not 750. Evidence: `models/ct_multidisease.model_card.json`, `ml/DATA_CARD.md`, and `ml/nv_resplit.py`.

Suggested latency note: “ct_multidisease is approximately 29 ms per 30 slices, FP32 model inference only; full pipeline is not included. INT8 was slower and its accuracy was not checked.” Evidence: the `ct_multidisease.fp32.30_slices` entry in `models/latency_table.json` and the model card.

## Proposed `docs/10_PROGRESS_CHECKLIST.md` changes

The following are suggested checklist updates for team approval:

1. Mark the segmentation training/export code item partial rather than complete, because the scripts and synthetic test exist but real metrics are pending. Evidence: `ml/test_seg_synthetic.py` real result is synthetic-only; no real checkpoint is in the repository.
2. Add a separate line for “Seg-CQ500 license and data layout documented.” Evidence: `ml/DATA_CARD.md` and the verified Zenodo record `https://zenodo.org/records/8063221`.
3. Add a separate line for “ONNX Runtime parity checked on target machine.” Keep it pending until `--parity-check` is run with the real exported file. Evidence: `ml/export_ich_seg_onnx.py` now records `parity_status` and supports a later check.
4. Add a separate line for “VAL per-scan Dice report.” Evidence: `ml/report_val_dice_per_scan.py`; it reads only the VAL split and does not change threshold selection.
5. Keep real segmentation Dice, CT-108 final result, dementia, MS, PHE, and CT tumor as pending/team-confirmation items. Evidence: `docs/P1_SKIPPED.md` and the absence of real result JSON files.
6. Keep NeuroVision as screening/demo only and add the patient-ID/leakage note and model-only FP32 latency note. Evidence: `ml/DATA_CARD.md`, `models/ct_multidisease.model_card.json`, and `models/latency_table.json`.
7. Do not tick any new segmentation, re-split, or leakage-review checklist item until the corresponding real-data command has been run and its output is saved. Evidence: current test scope is synthetic-only and the real datasets are absent.
8. If the `nv_resplit.py` safety checks are accepted, document that output deletion was removed, dangerous `--out` relationships are rejected before writes, and Windows symlink behavior remains untested. Evidence: `ml/nv_resplit.py` and the p1-finish2 report.

## Evidence boundary

No registry or checklist edit is made here. The proposal deliberately does not introduce a clinical status, a real segmentation metric, or a real model version that is not supported by a committed source file.
