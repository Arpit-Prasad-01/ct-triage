# P1 skipped and pending items

This project is a research prototype for decision support. These notes are not clinical coverage claims.

## Owner-reported segmentation run

Owner-reported local commits `852cb3d` (training fix) and `ec9b3d3` (segmentation card) are in this branch; the card is `models/ct_ich_seg.model_card.json`. Owner-reported facts: 33/6/12 train/VAL/TEST scans, 40 epochs, VAL-selected threshold `0.80` at the upper edge of the `0.2–0.8` grid, VAL mean Dice `0.682`, TEST n=12 mean Dice `0.493`, mean volume error `51.71 cm3`. Without CT-108, n=11 Dice `0.538` and error `11.78 cm3`; CT-108 was predicted `2.5` versus actual `493.4 cm3`, with cause unknown. Random-input ONNX parity reportedly passed for batches 1/2/5/30 at 256x256. The available P2 latency note measures roughly 1591 ms for the first 30 slices on CPU; this is not a full-series benchmark and is above the 500 ms target.

These are explicitly **owner-reported**, not independently verified here. Segmentation remains **EXPERIMENTAL / DEMO ONLY**; a small or empty mask must not rule out bleed or lower urgency.

## Skipped

- **CT tumor:** skipped because no training data was available. IEEE DataPort access was not available in current repository evidence.
- **Segmentation pipeline integration:** pending; segmentation is not yet connected to the pipeline.

## To be confirmed by the team

- **Dementia:** bonus MRI module; confirm dataset, owner, and whether it should remain demo-only.
- **MS lesions:** bonus MRI segmentation module; confirm data-license access before implementation.
- **PHE:** perihematomal edema segmentation; confirm dataset and whether this remains bonus scope.

## Still pending / missing in this repository

- Segmentation weights are kept outside git by design.
- Independent rerun of real Seg-CQ500 preparation, training, metrics, volume error, and parity.
- Segmentation latency measurement.
- Verification of the three `zooms` axis meanings; current code uses only their product for volume.
- Original NeuroVision notebook remains outside the repository. `ml/nv_resplit.py` is a path-parameterized reproduction of supplied source cells.
- Model weight files are not in git.
