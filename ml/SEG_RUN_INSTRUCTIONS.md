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

The order of the three `zooms` values is not verified. The code keeps the volume formula easy to change and currently uses only `product(zooms) / 1000` for cubic centimetres. On the verified CT-108 files, `[0.496, 0.496, 0.684]` gives a product-based volume of 493.4 cm3. Do not interpret individual zoom positions as `(dz, dy, dx)`.

Images are divided by 255 and ImageNet-normalised with mean `(0.485, 0.456, 0.406)` and std `(0.229, 0.224, 0.225)`.

## Quick CPU smoke test

From the repository root:

```bash
python -m pytest -q ml/test_seg_synthetic.py
```

This creates tiny synthetic NPZ files in a temporary directory, runs one training epoch, selects a threshold on validation only, evaluates the test scan once, exports ONNX, and checks PyTorch/ONNX Runtime parity when onnxruntime is installed. If onnxruntime is missing, export still succeeds and records parity as `not run`; it does not create repository model files.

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

Dice is computed per scan at native resolution. Predictions are upsampled to `mask_native` resolution before comparison. Volume is `positive_voxels * product(zooms) / 1000`; only the product is used because the individual zoom axis order is not verified. `CT-108` is printed separately when present.

For a validation-only per-scan report without selecting a threshold or reading TEST, run:

```bash
python ml/report_val_dice_per_scan.py \
  --data /kaggle/input/<seg-dataset>/seg_slices \
  --checkpoint /kaggle/working/ct_ich_seg/best.pt \
  --out /kaggle/working/ct_ich_seg_val_dice.json \
  --threshold 0.5 \
  --batch 16
```

The report treats two empty masks as Dice 1.0 and exactly one empty mask as Dice 0.0. The training script's batch-wise validation Dice can be biased because an all-empty batch receives a score of 1.0; use the per-scan report when reviewing validation behavior.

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

ONNX input is `images` `(N,3,H,W)` float32. Output is `mask_logits` `(N,1,H,W)`. If onnxruntime is present, export performs a random-batch parity check and fails if maximum absolute difference is at least `1e-3`. If it is absent, the model card records `parity_status: "not run"` and null parity. Run the check later with:

```bash
python ml/export_ich_seg_onnx.py --parity-check \
  --checkpoint /path/to/best.pt \
  --onnx /path/to/ct_ich_seg.onnx \
  --card /path/to/ct_ich_seg.model_card.json
```

The model card keeps unknown values null. Never commit `.onnx`, `.pt`, `.npy`, datasets, patient data, `.env`, or secrets.
