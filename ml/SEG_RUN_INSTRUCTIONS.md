# `ct_ich_seg` run instructions

This is a research-prototype segmentation training pipeline. It is not a medical device and it is not clinically validated. The private Seg-CQ500 data is not included in this repository.

## Data layout

Point `--data` at the directory containing `seg_split.json` and recursively discoverable files:

```text
seg_slices/
  seg_split.json
  train__<scan_id>.npz
  val__<scan_id>.npz
  test__<scan_id>.npz
```

Each NPZ contains `img` `(N,3,256,256)` uint8, `mask` `(N,256,256)` uint8, `slice_index`, and `zooms`. Validation/test may additionally contain `mask_native` `(N,512,512)`.

The loader assumes `zooms` is `(dz, dy, dx)` in millimetres. This order is not documented by the data owner; verify it on the real files before using volume numbers.

Images are divided by 255 and ImageNet-normalised with mean `(0.485, 0.456, 0.406)` and std `(0.229, 0.224, 0.225)`.

## Quick CPU smoke test

From the repository root:

```bash
python -m pytest -q ml/test_seg_synthetic.py
```

This creates tiny synthetic NPZ files in a temporary directory, runs one training epoch, selects a threshold on validation only, evaluates the test scan once, exports ONNX, and checks PyTorch/ONNX Runtime parity. It does not create repository model files.

## Kaggle training

Install the required packages in the Kaggle notebook environment, then run a one-epoch smoke run first:

```bash
python ml/train_ich_seg.py \
  --data /kaggle/input/<seg-dataset>/seg_slices \
  --out /kaggle/working/ct_ich_seg_smoke \
  --epochs 1 --batch 8 --workers 2
```

For a real run:

```bash
python ml/train_ich_seg.py \
  --data /kaggle/input/<seg-dataset>/seg_slices \
  --out /kaggle/working/ct_ich_seg \
  --epochs 20 --batch 16 --workers 2 --seed 42
```

The script uses CUDA automatically when available. Add `--cpu` to force CPU fallback. Best checkpoint is saved as `best.pt`; `history.json` contains measured training/validation values.

## Evaluation

Threshold candidates are scored on validation scans only. The selected threshold is then used for exactly one final test evaluation:

```bash
python ml/eval_ich_seg.py \
  --data /kaggle/input/<seg-dataset>/seg_slices \
  --checkpoint /kaggle/working/ct_ich_seg/best.pt \
  --out /kaggle/working/ct_ich_seg_test.json \
  --batch 16
```

Dice is computed per scan at native resolution. Predictions are upsampled to `mask_native` resolution before comparison. Volume is `positive_voxels * dz * dy * dx / 1000`; this is conditional on the zoom-order assumption above. `CT-108` is printed separately when present.

## ONNX export

Export only after evaluating the checkpoint:

```bash
python ml/export_ich_seg_onnx.py \
  --checkpoint /kaggle/working/ct_ich_seg/best.pt \
  --out /kaggle/working/ct_ich_seg_models \
  --metrics /kaggle/working/ct_ich_seg_test.json
```

Outputs:

```text
ct_ich_seg.onnx
ct_ich_seg.model_card.json
```

ONNX input is `images` `(N,3,H,W)` float32. Output is `mask_logits` `(N,1,H,W)`. The export performs a random-batch PyTorch/ONNX Runtime parity check and fails if maximum absolute difference is at least `1e-3`.

The model card keeps unknown values null. Never commit `.onnx`, `.pt`, `.npy`, datasets, patient data, `.env`, or secrets.
