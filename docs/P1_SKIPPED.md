# P1 skipped and pending items

This project is a research prototype for decision support. The items below are not clinical coverage claims.

## Skipped

- **CT tumor:** skipped because no training data was available. IEEE DataPort access was not available in the current repository evidence.

## To be confirmed by the team

- **Dementia:** bonus MRI module; confirm dataset, owner, and whether it should remain demo-only.
- **MS lesions:** bonus MRI segmentation module; confirm data-license access before implementation.
- **PHE:** perihematomal edema segmentation; confirm dataset and whether this remains bonus scope.

## Still pending

- Real Seg-CQ500 training and test results for `ct_ich_seg`.
- Verification of the three `zooms` axis meanings. Current code uses only their product for volume.
- Original NeuroVision re-split script/notebook code. No replacement script was added here.
- Segmentation data-preparation code for the private files. The current scripts consume the supplied NPZ layout but do not create that dataset.
- Real model files and a later ONNX Runtime parity run on the target machine.
