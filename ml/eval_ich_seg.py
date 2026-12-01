"""Evaluate ct_ich_seg without using test data to choose a threshold."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

from train_ich_seg import SmallUNet, SegSliceDataset, paths_for_split, seed_everything


def predict_scan(model, path: Path, device: torch.device, batch_size: int, threshold: float):
    dataset = SegSliceDataset([path])
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)
    predicted = []
    targets = []
    with torch.no_grad():
        for images, masks, _, _ in loader:
            logits = model(images.to(device)).cpu()
            predicted.append(logits)
            targets.append(masks)
    logits = torch.cat(predicted, dim=0)
    mask = torch.cat(targets, dim=0).numpy()[:, 0].astype(bool)
    with np.load(path) as data:
        native = data["mask_native"] if "mask_native" in data.files else data["mask"]
        zooms = np.asarray(data["zooms"], dtype=np.float64)
    native_height, native_width = native.shape[-2:]
    native_logits = F.interpolate(logits, size=(native_height, native_width), mode="bilinear", align_corners=False)
    predicted_native = (torch.sigmoid(native_logits)[:, 0].numpy() >= threshold)
    return predicted_native, native.astype(bool), zooms


def per_scan_metrics(model, paths, device, batch_size, threshold):
    rows = []
    for path in paths:
        prediction, target, zooms = predict_scan(model, path, device, batch_size, threshold)
        intersection = np.logical_and(prediction, target).sum()
        denominator = prediction.sum() + target.sum()
        dice = float((2 * intersection) / denominator) if denominator else 1.0
        voxel_cm3 = float(np.prod(zooms) / 1000.0)
        predicted_volume = float(prediction.sum() * voxel_cm3)
        target_volume = float(target.sum() * voxel_cm3)
        rows.append({
            "scan_id": path.stem.split("__", 1)[-1],
            "dice": dice,
            "predicted_volume_cm3": predicted_volume,
            "target_volume_cm3": target_volume,
            "volume_error_cm3": abs(predicted_volume - target_volume),
        })
    return rows


def choose_threshold(model, val_paths, device, batch_size):
    candidates = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80]
    scores = []
    for threshold in candidates:
        rows = per_scan_metrics(model, val_paths, device, batch_size, threshold)
        score = float(np.mean([row["dice"] for row in rows])) if rows else 0.0
        scores.append({"threshold": threshold, "mean_dice": score})
    best = max(scores, key=lambda row: row["mean_dice"])
    return float(best["threshold"]), scores


def evaluate(args):
    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    checkpoint = torch.load(args.checkpoint, map_location=device)
    model = SmallUNet(checkpoint.get("base_channels", 16)).to(device)
    model.load_state_dict(checkpoint["model"])
    model.eval()
    val_paths = paths_for_split(args.data, "val")
    test_paths = paths_for_split(args.data, "test")
    threshold, threshold_scores = choose_threshold(model, val_paths, device, args.batch)
    print(f"selected validation threshold={threshold:.2f}")
    # Test is evaluated once, after threshold selection is complete.
    test_rows = per_scan_metrics(model, test_paths, device, args.batch, threshold)
    mean_dice = float(np.mean([row["dice"] for row in test_rows])) if test_rows else None
    mean_volume_error = float(np.mean([row["volume_error_cm3"] for row in test_rows])) if test_rows else None
    ct108 = next((row for row in test_rows if row["scan_id"] == "CT-108"), None)
    result = {
        "threshold_selected_on": "val",
        "threshold": threshold,
        "val_threshold_scores": threshold_scores,
        "test_mean_dice": mean_dice,
        "test_mean_volume_error_cm3": mean_volume_error,
        "test_scans": test_rows,
        "test_CT-108": ct108,
        "zooms_assumption": "zoom axis order is not verified; volume uses only product(zooms) in mm^3 / 1000",
    }
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("threshold", "test_mean_dice", "test_mean_volume_error_cm3", "test_CT-108")}, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    evaluate(args)


if __name__ == "__main__":
    main()
