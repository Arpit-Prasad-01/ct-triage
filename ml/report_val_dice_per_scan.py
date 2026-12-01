"""Report per-scan Dice on VAL only.

This script does not choose a threshold, modify a checkpoint, or read TEST.
Empty-mask behavior: if both prediction and target are empty, Dice is 1.0;
if only one is empty, Dice is 0.0.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from eval_ich_seg import per_scan_metrics
from train_ich_seg import SmallUNet, paths_for_split, seed_everything


def report_val(args):
    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    checkpoint = torch.load(args.checkpoint, map_location=device)
    model = SmallUNet(checkpoint.get("base_channels", 16)).to(device)
    model.load_state_dict(checkpoint["model"])
    model.eval()
    val_paths = paths_for_split(args.data, "val")
    rows = per_scan_metrics(model, val_paths, device, args.batch, args.threshold)
    result = {
        "split": "val",
        "threshold": args.threshold,
        "empty_mask_rule": "both empty => Dice 1.0; exactly one empty => Dice 0.0",
        "batch_validation_bias_note": "The training script's batch-wise validation Dice gives an empty batch a score of 1.0. This report is per scan and makes empty-mask handling explicit.",
        "scans": rows,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    report_val(args)


if __name__ == "__main__":
    main()
