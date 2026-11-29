"""Train the ct_ich_seg U-Net on Seg-CQ500-style NPZ scans.

The private dataset is not included. Each scan NPZ contains img, mask,
slice_index, and zooms; validation/test may also contain mask_native.
The zoom-axis order is not verified. The volume code deliberately uses only
the product of the three zoom values in millimetres, divided by 1000.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

MEAN = torch.tensor([0.485, 0.456, 0.406], dtype=torch.float32).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225], dtype=torch.float32).view(3, 1, 1)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def find_scan_files(data_dir: str | Path) -> dict[str, Path]:
    root = Path(data_dir)
    files = {}
    for path in root.rglob("*.npz"):
        stem = path.stem
        if "__" in stem:
            split, scan_id = stem.split("__", 1)
            files[f"{split}::{scan_id}"] = path
    return files


def load_split(data_dir: str | Path) -> dict[str, list[str]]:
    root = Path(data_dir)
    candidates = list(root.rglob("seg_split.json"))
    if not candidates:
        raise FileNotFoundError(f"seg_split.json not found below {root}")
    with candidates[0].open(encoding="utf-8") as handle:
        split = json.load(handle)
    for name in ("train", "val", "test"):
        if name not in split or not isinstance(split[name], list):
            raise ValueError(f"seg_split.json must contain a list named {name}")
    return split


def normalise_images(images: np.ndarray) -> torch.Tensor:
    if images.ndim != 4 or images.shape[1] != 3:
        raise ValueError(f"img must have shape (N,3,H,W), got {images.shape}")
    x = torch.from_numpy(images.astype(np.float32) / 255.0)
    return (x - MEAN) / STD


class SegSliceDataset(Dataset):
    def __init__(self, scan_paths: list[Path], train: bool = False):
        self.items: list[tuple[Path, int]] = []
        self.scan_paths = scan_paths
        self.train = train
        self._arrays: dict[Path, dict[str, np.ndarray]] = {}
        for path in scan_paths:
            with np.load(path) as data:
                count = int(data["img"].shape[0])
            self.items.extend((path, index) for index in range(count))

    def __len__(self) -> int:
        return len(self.items)

    def _load(self, path: Path) -> dict[str, np.ndarray]:
        if path not in self._arrays:
            with np.load(path) as data:
                self._arrays[path] = {key: data[key] for key in data.files}
        return self._arrays[path]

    def __getitem__(self, index: int):
        path, slice_index = self.items[index]
        data = self._load(path)
        image = torch.from_numpy(data["img"][slice_index].astype(np.float32) / 255.0)
        mask = torch.from_numpy((data["mask"][slice_index] > 0).astype(np.float32))[None]
        if self.train:
            if random.random() < 0.5:
                image = torch.flip(image, dims=[2])
                mask = torch.flip(mask, dims=[2])
            if random.random() < 0.25:
                image = torch.clamp(image * random.uniform(0.9, 1.1), 0, 1)
        image = (image - MEAN) / STD
        return image, mask, str(path), slice_index


class DoubleConv(nn.Module):
    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            nn.GroupNorm(4, out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            nn.GroupNorm(4, out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.block(x)


class SmallUNet(nn.Module):
    def __init__(self, base_channels: int = 16):
        super().__init__()
        self.down1 = DoubleConv(3, base_channels)
        self.down2 = DoubleConv(base_channels, base_channels * 2)
        self.down3 = DoubleConv(base_channels * 2, base_channels * 4)
        self.up2 = DoubleConv(base_channels * 4 + base_channels * 2, base_channels * 2)
        self.up1 = DoubleConv(base_channels * 2 + base_channels, base_channels)
        self.head = nn.Conv2d(base_channels, 1, 1)

    def forward(self, x):
        first = self.down1(x)
        second = self.down2(F.max_pool2d(first, 2))
        bottom = self.down3(F.max_pool2d(second, 2))
        up_second = F.interpolate(bottom, size=second.shape[-2:], mode="bilinear", align_corners=False)
        up_second = self.up2(torch.cat([up_second, second], dim=1))
        up_first = F.interpolate(up_second, size=first.shape[-2:], mode="bilinear", align_corners=False)
        up_first = self.up1(torch.cat([up_first, first], dim=1))
        return self.head(up_first)


def dice_score(logits: torch.Tensor, target: torch.Tensor, threshold: float = 0.5, eps: float = 1e-6) -> float:
    prediction = (torch.sigmoid(logits) >= threshold).float()
    intersection = (prediction * target).sum().item()
    denominator = prediction.sum().item() + target.sum().item()
    return float((2 * intersection + eps) / (denominator + eps)) if denominator else 1.0


def dice_loss(logits: torch.Tensor, target: torch.Tensor, eps: float = 1.0) -> torch.Tensor:
    probability = torch.sigmoid(logits)
    intersection = (probability * target).sum()
    denominator = probability.sum() + target.sum()
    return 1 - (2 * intersection + eps) / (denominator + eps)


def combined_loss(logits, target):
    return F.binary_cross_entropy_with_logits(logits, target) + dice_loss(logits, target)


def paths_for_split(data_dir: str | Path, split_name: str) -> list[Path]:
    split = load_split(data_dir)
    files = find_scan_files(data_dir)
    paths = []
    for scan_id in split[split_name]:
        key = f"{split_name}::{scan_id}"
        if key not in files:
            raise FileNotFoundError(f"No {split_name}__{scan_id}.npz found below {data_dir}")
        paths.append(files[key])
    return paths


def run_validation(model, loader, device, threshold: float = 0.5) -> float:
    """Mean per-scan Dice. Empty target with empty prediction scores 1.0."""
    model.eval()
    counts = {}  # scan path -> [intersection, predicted pixels, target pixels]
    with torch.no_grad():
        for images, masks, paths, _ in loader:
            prediction = torch.sigmoid(model(images.to(device)).float()).cpu() >= threshold
            target = masks > 0.5
            for i, path in enumerate(paths):
                row = counts.setdefault(path, [0, 0, 0])
                row[0] += int((prediction[i] & target[i]).sum())
                row[1] += int(prediction[i].sum())
                row[2] += int(target[i].sum())
    scores = [2 * i / (p + t) if p + t else 1.0 for i, p, t in counts.values()]
    return float(np.mean(scores)) if scores else 0.0


def train(args):
    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() and not args.cpu else "cpu")
    train_paths = paths_for_split(args.data, "train")
    val_paths = paths_for_split(args.data, "val")
    train_loader = DataLoader(SegSliceDataset(train_paths, train=True), batch_size=args.batch, shuffle=True, num_workers=args.workers)
    val_loader = DataLoader(SegSliceDataset(val_paths), batch_size=args.batch, shuffle=False, num_workers=args.workers)
    model = SmallUNet(args.base_channels).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    scaler = torch.cuda.amp.GradScaler(enabled=device.type == "cuda")
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    best = -1.0
    history = []
    for epoch in range(args.epochs):
        model.train()
        losses = []
        for images, masks, _, _ in train_loader:
            images, masks = images.to(device), masks.to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
                logits = model(images)
            loss = combined_loss(logits.float(), masks)  # loss in float32
            if not torch.isfinite(loss):
                raise RuntimeError(f"Loss became {loss.item()} in epoch {epoch + 1}. Training stopped.")
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)  # unscale first, then clip
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            losses.append(float(loss.item()))
        val_dice = run_validation(model, val_loader, device, 0.5)
        record = {"epoch": epoch + 1, "train_loss": float(np.mean(losses)), "val_dice_at_0.5": val_dice}
        history.append(record)
        print(json.dumps(record), flush=True)
        (output / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        if val_dice > best:
            best = val_dice
            torch.save({"model": model.state_dict(), "base_channels": args.base_channels, "epoch": epoch + 1, "val_dice_at_0.5": val_dice}, output / "best.pt")
    print(f"saved best.pt; best_val_dice_at_0.5={best:.6f}; device={device}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--base-channels", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--smoke", action="store_true", help="Use a tiny random tensor to check the model only")
    args = parser.parse_args()
    if args.smoke:
        seed_everything(args.seed)
        model = SmallUNet(args.base_channels)
        output = model(torch.randn(2, 3, 32, 32))
        print("SMOKE TEST OK", tuple(output.shape))
        return
    train(args)


if __name__ == "__main__":
    main()
