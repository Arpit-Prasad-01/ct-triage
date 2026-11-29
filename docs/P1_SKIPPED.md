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
- Original NeuroVision notebook remains outside the repository. `ml/nv_resplit.py` is a path-parameterized reproduction of the supplied source cells.
- Real Seg-CQ500 data preparation remains untested here. `ml/prepare_seg_data.py` is a path-parameterized reproduction of the supplied source cells, but no dataset was included or generated in the repository.
- Real model files and a later ONNX Runtime parity run on the target machine.
