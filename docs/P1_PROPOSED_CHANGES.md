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

## Proposed `docs/10_PROGRESS_CHECKLIST.md` changes

The following are suggested checklist updates for team approval:

1. Mark the segmentation training/export code item partial rather than complete, because the scripts and synthetic test exist but real metrics are pending. Evidence: `ml/test_seg_synthetic.py` real result is synthetic-only; no real checkpoint is in the repository.
2. Add a separate line for “Seg-CQ500 license and data layout documented.” Evidence: `ml/DATA_CARD.md` and the verified Zenodo record `https://zenodo.org/records/8063221`.
3. Add a separate line for “ONNX Runtime parity checked on target machine.” Keep it pending until `--parity-check` is run with the real exported file. Evidence: `ml/export_ich_seg_onnx.py` now records `parity_status` and supports a later check.
4. Add a separate line for “VAL per-scan Dice report.” Evidence: `ml/report_val_dice_per_scan.py`; it reads only the VAL split and does not change threshold selection.
5. Keep real segmentation Dice, CT-108 final result, dementia, MS, PHE, and CT tumor as pending/team-confirmation items. Evidence: `docs/P1_SKIPPED.md` and the absence of real result JSON files.

## Evidence boundary

No registry or checklist edit is made here. The proposal deliberately does not introduce a clinical status, a real segmentation metric, or a real model version that is not supported by a committed source file.
