"""Re-split NeuroVision-CT by the supplied near-duplicate grouping logic.

The final source cell uses a 16x16 binary average hash and distance <= 2.
This script creates symlinks and a manifest under user-supplied paths only.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SPLITS = ["Training Set", "Validation Set", "Test Set"]
FOLDERS = [
    "Intracerebral Hemorrhage",
    "Ischemic Stroke",
    "Hydrocephalus",
    "Traumatic Skull Fracture",
    "Normal",
]
HASH_THRESHOLD = 2


def validate_output_paths(base: Path, out: Path, manifest: Path) -> None:
    """Reject output paths that could delete or write into the input tree."""
    if not base.is_dir():
        raise ValueError(f"--base must be an existing directory: {base}")
    if out == base or base in out.parents or out in base.parents:
        raise ValueError("--out cannot be --base, inside --base, or an ancestor of --base")
    if manifest == base or base in manifest.parents:
        raise ValueError("--manifest cannot be inside --base")
    if out.is_symlink():
        raise ValueError(f"--out cannot be an existing symlink: {out}")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"--out must be missing or an empty directory: {out}")


def collect_items(base: Path) -> list[tuple[Path, int, str]]:
    items = []
    for split in SPLITS:
        for class_index, folder in enumerate(FOLDERS):
            directory = base / split / folder
            for filename in sorted(directory.iterdir()):
                if filename.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    items.append((filename, class_index, split))
    if not items:
        raise FileNotFoundError(f"No NeuroVision image files found under {base}")
    return items


def image_bits(items: list[tuple[Path, int, str]]) -> np.ndarray:
    rows = []
    for path, _, _ in items:
        array = np.asarray(Image.open(path).convert("L").resize((16, 16)), np.float32)
        rows.append((array > array.mean()).ravel())
    return np.stack(rows).astype(np.float32)


def distance(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    return left.shape[1] - (left @ right.T + (1 - left) @ (1 - right).T)


def grouped_indices(bits: np.ndarray) -> tuple[dict[int, list[int]], np.ndarray]:
    rows, columns = [], []
    for start in range(0, len(bits), 500):
        row, column = np.nonzero(distance(bits[start : start + 500], bits) <= HASH_THRESHOLD)
        rows.append(row + start)
        columns.append(column)
    rows, columns = np.concatenate(rows), np.concatenate(columns)
    group_ids = connected_components(
        coo_matrix((np.ones(len(rows)), (rows, columns)), shape=(len(bits), len(bits))),
        directed=False,
    )[1]
    groups: dict[int, list[int]] = {}
    for index, group_id in enumerate(group_ids):
        groups.setdefault(int(group_id), []).append(index)
    return groups, group_ids


def assign_groups(items: list[tuple[Path, int, str]], groups: dict[int, list[int]]) -> np.ndarray:
    total = np.bincount([item[1] for item in items], minlength=5)
    ratio = np.array([sum(item[2] == split for item in items) for split in SPLITS]) / len(items)
    target = np.outer(total, ratio)
    got = np.zeros_like(target)
    order = list(groups.values())
    random.Random(42).shuffle(order)
    order.sort(key=len, reverse=True)
    assign = np.zeros(len(items), dtype=int)
    for group in order:
        counts = np.bincount([items[index][1] for index in group], minlength=5)
        need = (target - got) / np.maximum(target, 1)
        split_index = int((counts @ need).argmax())
        got[:, split_index] += counts
        assign[group] = split_index
    return assign


def write_resplit(base: Path, items: list[tuple[Path, int, str]], group_ids: np.ndarray, assign: np.ndarray, out: Path, manifest: Path) -> None:
    for split in SPLITS:
        for folder in FOLDERS:
            (out / split / folder).mkdir(parents=True, exist_ok=True)

    records = []
    for index, (source, class_index, old_split) in enumerate(items):
        new_split = SPLITS[assign[index]]
        destination = out / new_split / FOLDERS[class_index] / (old_split.split()[0] + "__" + source.name)
        destination.symlink_to(source)
        records.append(
            {
                "file": str(source.relative_to(base)),
                "new_split": new_split,
                "group": int(group_ids[index]),
                "hash_threshold": HASH_THRESHOLD,
            }
        )
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(records), encoding="utf-8")


def print_results(items: list[tuple[Path, int, str]], bits: np.ndarray, assign: np.ndarray, groups: dict[int, list[int]]) -> None:
    total = np.bincount([item[1] for item in items], minlength=5)
    ratio = np.array([sum(item[2] == split for item in items) for split in SPLITS]) / len(items)
    target = np.outer(total, ratio)
    got = np.zeros_like(target)
    order = list(groups.values())
    random.Random(42).shuffle(order)
    order.sort(key=len, reverse=True)
    for group in order:
        counts = np.bincount([items[index][1] for index in group], minlength=5)
        got[:, int(assign[group[0]])] += counts
    print("groups:", len(groups), " largest:", max(map(len, groups.values())), " mixed-class groups:", sum(len({items[i][1] for i in group}) > 1 for group in groups.values()))
    print("new counts per class [train, val, test]:")
    for class_index, folder in enumerate(FOLDERS):
        print(f"  {folder:26s}", got[class_index].astype(int).tolist())

    train = np.nonzero(assign == 0)[0]
    for split_index, name in ((1, "val"), (2, "test")):
        held_out = np.nonzero(assign == split_index)[0]
        bad = sum(int((distance(bits[held_out[start : start + 500]], bits[train]).min(1) <= 10).sum()) for start in range(0, len(held_out), 500))
        print(f"{name}: images with near-duplicate in new train = {bad}")

    test = np.nonzero(assign == 2)[0]
    distances = np.concatenate([distance(bits[test[start : start + 500]], bits[train]) for start in range(0, len(test), 500)])
    minimum = distances.min(1)
    print("test images:", len(test))
    for threshold in [2, 4, 6, 10]:
        print(f"  test with a train match at distance <= {threshold}: {int((minimum <= threshold).sum())}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True, help="NeuroVision root containing the three split folders")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for symlinks")
    parser.add_argument("--manifest", type=Path, required=True, help="Output JSON manifest path")
    args = parser.parse_args()

    if args.out.is_symlink():
        raise ValueError(f"--out cannot be an existing symlink: {args.out}")
    base = args.base.resolve()
    out = args.out.resolve()
    manifest = args.manifest.resolve()
    validate_output_paths(base, out, manifest)
    items = collect_items(base)
    print("images:", len(items), " old split ratio:", np.array([sum(item[2] == split for item in items) for split in SPLITS]) / len(items))
    bits = image_bits(items)
    groups, group_ids = grouped_indices(bits)
    assign = assign_groups(items, groups)
    print_results(items, bits, assign, groups)
    write_resplit(base, items, group_ids, assign, out, manifest)


if __name__ == "__main__":
    main()
