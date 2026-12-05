"""Create simple EDA PNGs from datasets supplied by the operator.

No data is bundled with this repository. The script never creates synthetic
medical samples: when an input dataset is absent it prints NOT AVAILABLE and
skips that dataset's figures.

Examples:
    python ml/eda_report.py
    python ml/eda_report.py --neurovision-root /path/to/NeuroVision-CT
    python ml/eda_report.py --rsna-csv /path/to/rsna_subset_split.csv
        --rsna-base /path/to/rsna-intracranial-hemorrhage-detection
    python ml/eda_report.py --seg-root /path/to/seg_slices
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
CLASS_NAMES = {
    "Intracerebral Hemorrhage": "hemorrhage",
    "Ischemic Stroke": "ischemic_stroke",
    "Hydrocephalus": "hydrocephalus",
    "Traumatic Skull Fracture": "skull_fracture",
    "Normal": "normal",
    "glioma": "glioma",
    "meningioma": "meningioma",
    "pituitary": "pituitary",
    "notumor": "no_tumor",
}


def write_bar_chart(path: Path, title: str, values: dict[str, int]) -> None:
    """Write a plain bar chart using Pillow; no plotting package is required."""
    width, height = 1200, 700
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 30), title, fill="black")
    if not values:
        return
    max_value = max(values.values()) or 1
    labels = list(values)
    chart_left, chart_top = 70, 100
    chart_width, chart_height = width - 120, height - 190
    bar_width = max(8, chart_width // max(len(labels) * 2, 1))
    gap = bar_width
    for index, label in enumerate(labels):
        x0 = chart_left + index * (bar_width + gap)
        bar_height = int(chart_height * values[label] / max_value)
        y0 = chart_top + chart_height - bar_height
        draw.rectangle((x0, y0, x0 + bar_width, chart_top + chart_height), fill="#2f6bff")
        draw.text((x0, chart_top + chart_height + 12), label[:18], fill="black")
        draw.text((x0, max(105, y0 - 22)), str(values[label]), fill="black")
    image.save(path)


def write_sample_grid(path: Path, title: str, samples: list[tuple[Path, str]]) -> None:
    """Write a grid only from real files found in an input dataset."""
    thumb_size, columns, rows = 180, 5, 4
    image = Image.new("RGB", (columns * thumb_size, rows * (thumb_size + 35)), "white")
    draw = ImageDraw.Draw(image)
    draw.text((8, 8), title, fill="black")
    for index, (sample, label) in enumerate(samples[: columns * rows]):
        x = (index % columns) * thumb_size
        y = (index // columns) * (thumb_size + 35) + 28
        try:
            thumb = Image.open(sample).convert("L")
            thumb.thumbnail((thumb_size - 12, thumb_size - 12))
            tile = Image.new("RGB", (thumb_size, thumb_size), "#eeeeee")
            tile.paste(thumb.convert("RGB"), ((thumb_size - thumb.width) // 2, (thumb_size - thumb.height) // 2))
            image.paste(tile, (x, y))
            draw.text((x + 5, y + thumb_size + 4), label[:22], fill="black")
        except (OSError, ValueError) as error:
            print(f"WARNING: could not read sample {sample}: {error}")
    image.save(path)


def write_split_chart(path: Path, title: str, values: dict[str, int]) -> None:
    write_bar_chart(path, title, values)


def image_files(root: Path) -> Iterable[Path]:
    return (path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def eda_folder_dataset(name: str, root: Path, out_dir: Path, split_override: dict[str, int] | None = None) -> bool:
    if not root.is_dir():
        print(f"NOT AVAILABLE: {name} dataset root: {root}")
        return False
    counts: Counter[str] = Counter()
    splits: Counter[str] = Counter()
    samples: list[tuple[Path, str]] = []
    for path in image_files(root):
        relative_parts = path.relative_to(root).parts
        split = next((part for part in relative_parts if part in {"Train", "Test", "Training Set", "Validation Set", "Test Set"}), "unknown")
        label = next((CLASS_NAMES[part] for part in relative_parts if part in CLASS_NAMES), "unknown")
        counts[label] += 1
        splits[split] += 1
        if len(samples) < 20:
            samples.append((path, label))
    if not counts:
        print(f"NOT AVAILABLE: {name} image files under {root}")
        return False
    write_bar_chart(out_dir / f"{name}_class_counts.png", f"{name}: class counts", dict(counts))
    write_sample_grid(out_dir / f"{name}_sample_grid.png", f"{name}: sample grid", samples)
    split_values = split_override or dict(splits)
    write_split_chart(out_dir / f"{name}_split_sizes.png", f"{name}: split sizes", split_values)
    print(f"EDA written: {name} ({sum(counts.values())} images)")
    return True


def write_dicom_sample_grid(path: Path, title: str, samples: list[tuple[Path, str]]) -> None:
    """Render one real DICOM sample per selected class into a grid."""
    try:
        import pydicom
    except ImportError as error:
        print(f"NOT AVAILABLE: pydicom is required for RSNA DICOM sample grid: {error}")
        return
    tile_size, columns = 220, 3
    rows = max(1, (len(samples) + columns - 1) // columns)
    image = Image.new("RGB", (columns * tile_size, rows * (tile_size + 35)), "white")
    draw = ImageDraw.Draw(image)
    draw.text((8, 8), title, fill="black")
    for index, (sample, label) in enumerate(samples):
        x = (index % columns) * tile_size
        y = (index // columns) * (tile_size + 35) + 28
        try:
            ds = pydicom.dcmread(sample)
            array = ds.pixel_array.astype(np.float32)
            slope = float(getattr(ds, "RescaleSlope", 1) or 1)
            intercept = float(getattr(ds, "RescaleIntercept", 0) or 0)
            array = array * slope + intercept
            lo, hi = np.percentile(array, [1, 99])
            if hi <= lo:
                lo, hi = float(array.min()), float(array.max() or 1)
            array = np.clip((array - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)
            thumb = Image.fromarray(array, mode="L")
            thumb.thumbnail((tile_size - 12, tile_size - 12))
            tile = Image.new("RGB", (tile_size, tile_size), "#eeeeee")
            tile.paste(thumb.convert("RGB"), ((tile_size - thumb.width) // 2, (tile_size - thumb.height) // 2))
            image.paste(tile, (x, y))
            draw.text((x + 5, y + tile_size + 4), label[:24], fill="black")
        except (OSError, ValueError, AttributeError) as error:
            print(f"WARNING: could not read DICOM sample {sample}: {error}")
    image.save(path)


def eda_rsna(csv_path: Path | None, rsna_base: Path | None, out_dir: Path) -> bool:
    if csv_path is None or not csv_path.is_file():
        print(f"NOT AVAILABLE: RSNA split CSV: {csv_path or '<not supplied>'}")
        return False
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        print(f"NOT AVAILABLE: RSNA split CSV has no rows: {csv_path}")
        return False
    label_columns = [name for name in ("any", "epidural", "intraparenchymal", "intraventricular", "subarachnoid", "subdural") if name in rows[0]]
    class_counts = {name: sum(int(float(row.get(name) or 0)) for row in rows) for name in label_columns}
    split_counts = Counter(row.get("split", "unknown") for row in rows)
    write_bar_chart(out_dir / "rsna_class_counts.png", "RSNA: positive class counts", class_counts)
    write_bar_chart(out_dir / "rsna_split_sizes.png", "RSNA: split sizes", dict(split_counts))
    if rsna_base is None or not rsna_base.is_dir():
        print(f"NOT AVAILABLE: RSNA DICOM sample grid base: {rsna_base or '<not supplied>'}")
        return True
    selected: dict[str, Path] = {}
    for row in rows:
        image_id = row.get("image_id", "")
        path = rsna_base / "stage_2_train" / f"{image_id}.dcm"
        if not path.is_file():
            continue
        for label in label_columns:
            if int(float(row.get(label, 0) or 0)) and label not in selected:
                selected[label] = path
    missing = [label for label in label_columns if label not in selected]
    if missing:
        print(f"NOT AVAILABLE: RSNA DICOM samples for classes: {', '.join(missing)}")
    if selected:
        write_dicom_sample_grid(
            out_dir / "rsna_sample_grid.png",
            "RSNA: one real DICOM sample per class",
            [(selected[label], label) for label in label_columns if label in selected],
        )
    return True


def eda_seg(root: Path | None, out_dir: Path) -> bool:
    if root is None or not root.is_dir():
        print(f"NOT AVAILABLE: Seg-CQ500 NPZ root: {root or '<not supplied>'}")
        return False
    split_file = root / "seg_split.json"
    if not split_file.is_file():
        print(f"NOT AVAILABLE: seg_split.json under {root}")
        return False
    split = json.loads(split_file.read_text(encoding="utf-8"))
    split_sizes = {name: len(items) for name, items in split.items()}
    class_counts = {"non_empty_scan": 0, "empty_scan": 0}
    samples: list[tuple[Path, str]] = []
    for split_name, scan_ids in split.items():
        for scan_id in scan_ids:
            path = root / f"{split_name}__{scan_id}.npz"
            if not path.is_file():
                continue
            with np.load(path) as data:
                positive = bool(np.asarray(data["mask"]).any())
                image = np.asarray(data["img"])[len(data["img"]) // 2]
            class_counts["non_empty_scan" if positive else "empty_scan"] += 1
            if len(samples) < 20:
                png_path = out_dir / f"_eda_{split_name}_{scan_id}.png"
                Image.fromarray(image[0].astype(np.uint8)).save(png_path)
                samples.append((png_path, split_name))
    if not samples:
        print(f"NOT AVAILABLE: Seg-CQ500 NPZ files under {root}")
        return False
    write_bar_chart(out_dir / "seg_cq500_class_counts.png", "Seg-CQ500: scan mask counts", class_counts)
    write_bar_chart(out_dir / "seg_cq500_split_sizes.png", "Seg-CQ500: split sizes", split_sizes)
    write_sample_grid(out_dir / "seg_cq500_sample_grid.png", "Seg-CQ500: real sample slices", samples)
    for sample, _ in samples:
        sample.unlink(missing_ok=True)
    return True


def manifest_split_sizes(path: Path) -> dict[str, int] | None:
    """Read the new_split field used by ml/nv_resplit.py."""
    if not path.is_file():
        print(f"NOT AVAILABLE: NeuroVision training split manifest: {path}")
        return None
    records = json.loads(path.read_text(encoding="utf-8"))
    counts = Counter(record.get("new_split", "unknown") for record in records)
    return dict(counts)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path("docs/figures"))
    parser.add_argument("--rsna-csv", type=Path)
    parser.add_argument("--rsna-base", type=Path, help="RSNA root containing stage_2_train/*.dcm")
    parser.add_argument("--neurovision-root", type=Path)
    parser.add_argument("--neurovision-manifest", type=Path, default=Path("models/nv_resplit_manifest.json"))
    parser.add_argument("--mri-root", type=Path)
    parser.add_argument("--seg-root", type=Path)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    eda_rsna(args.rsna_csv, args.rsna_base, args.out_dir)
    nv_manifest_counts = manifest_split_sizes(args.neurovision_manifest)
    eda_folder_dataset(
        "neurovision",
        args.neurovision_root or Path("data/neurovision"),
        args.out_dir,
        split_override=nv_manifest_counts,
    )
    eda_folder_dataset("mri_tumor", args.mri_root or Path("data/mri_tumor"), args.out_dir)
    eda_seg(args.seg_root or Path("data/seg_cq500"), args.out_dir)


if __name__ == "__main__":
    main()
