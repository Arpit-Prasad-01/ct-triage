"""Prepare Seg-CQ500 NPZ slices from NIfTI volumes.

This is a direct, path-parameterized version of the supplied source cells.
It does not train a model or claim real evaluation results.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

SIZE = 256
WINDOWS = [(80, 40), (200, 80), (2800, 600)]


def to_view(volume: np.ndarray) -> np.ndarray:
    """Convert LAS (x,y,z) to (z,row,col), matching the source cell."""
    return np.ascontiguousarray(volume.transpose(2, 1, 0)[:, ::-1, :])


def inspect_volumes(volumes: Path) -> pd.DataFrame:
    rows = []
    for directory in sorted(volumes.glob("CQ500-CT-*")):
        ct = nib.load(str(directory / "CT.nii"))
        mask_file = nib.load(str(directory / "ICH_mask.nii.gz"))
        mask = np.asanyarray(mask_file.dataobj)
        rows.append(
            {
                "name": directory.name,
                "ct_shape": ct.shape,
                "mask_shape": mask.shape,
                "zoom": tuple(round(float(z), 2) for z in ct.header.get_zooms()),
                "ich_vox": int((mask > 0).sum()),
                "ich_cm3": round(
                    float((mask > 0).sum() * np.prod(mask_file.header.get_zooms()) / 1000),
                    1,
                ),
                "same_shape": ct.shape == mask.shape,
                "orient": "".join(nib.aff2axcodes(ct.affine)),
            }
        )
    if not rows:
        raise FileNotFoundError(f"No CQ500-CT-* directories found under {volumes}")
    return pd.DataFrame(rows)


def make_split(frame: pd.DataFrame, output: Path) -> dict[str, list[str]]:
    rng = np.random.default_rng(42)
    names = frame.sort_values(["ich_cm3", "name"]).name.tolist()

    def pick(values: list[str], count: int) -> list[str]:
        return [str(rng.choice(part)) for part in np.array_split(np.array(values), count)]

    test = pick(names, 12)
    val = pick([x for x in names if x not in test], 6)
    train = [x for x in names if x not in test + val]
    split = {"train": train, "val": val, "test": test}
    output.write_text(json.dumps(split, indent=1), encoding="utf-8")

    indexed = frame.set_index("name")
    for part, names_part in split.items():
        volume = indexed.loc[names_part, "ich_cm3"]
        print(
            f"{part:5s} n={len(names_part)}  volume cm3: "
            f"min {volume.min():.1f}  median {volume.median():.1f}  max {volume.max():.1f}"
        )
    print("overlap:", len(set(train) & set(val)) + len(set(train) & set(test)) + len(set(val) & set(test)))
    print("total unique:", len(set(train + val + test)))
    return split


def prepare_slices(volumes: Path, output: Path, split: dict[str, list[str]]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    total = {part: 0 for part in split}

    for part, names in split.items():
        for name in names:
            ct = nib.load(str(volumes / name / "CT.nii"))
            mask_file = nib.load(str(volumes / name / "ICH_mask.nii.gz"))
            assert "".join(nib.aff2axcodes(ct.affine)) == "LAS", name
            hu = to_view(ct.get_fdata(dtype=np.float32))
            mask = to_view((np.asanyarray(mask_file.dataobj) > 0).astype(np.uint8))
            zooms = [float(z) for z in ct.header.get_zooms()[:3]]
            step = max(1, int(round(2.5 / zooms[2]))) if part == "train" else 1
            indices = np.arange(0, len(hu), step)
            images, masks = [], []

            for start in range(0, len(indices), 32):
                selected = indices[start : start + 32]
                h = torch.from_numpy(hu[selected])
                x = torch.stack(
                    [
                        (h.clamp(level - width / 2, level + width / 2) - (level - width / 2)) / width
                        for width, level in WINDOWS
                    ],
                    1,
                )
                x = F.interpolate(x, size=(SIZE, SIZE), mode="bilinear", align_corners=False, antialias=True)
                images.append((x.clamp(0, 1) * 255).round().byte().numpy())
                y = F.interpolate(torch.from_numpy(mask[selected]).float()[:, None], size=(SIZE, SIZE), mode="area")
                masks.append((y[:, 0] >= 0.5).numpy().astype(np.uint8))

            resized_masks = np.concatenate(masks)
            extra = {} if part == "train" else {"mask_native": mask}
            np.savez_compressed(
                output / f"{part}__{name}.npz",
                img=np.concatenate(images),
                mask=resized_masks,
                slice_index=indices,
                zooms=np.array(zooms),
                **extra,
            )
            total[part] += len(indices)
            middle = hu[len(hu) // 2]
            print(
                f"{part:5s} {name:14s} slices {len(indices):3d}  "
                f"mask slices {int(resized_masks.any((1, 2)).sum()):3d}"
                f"  HU min {middle.min():.0f} max {middle.max():.0f}"
            )

    (output / "seg_split.json").write_text(json.dumps(split, indent=1), encoding="utf-8")
    print("slices per split:", total)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--volumes", type=Path, required=True, help="Directory containing CQ500-CT-* folders")
    parser.add_argument("--split-out", type=Path, required=True, help="Path for seg_split.json")
    parser.add_argument("--out", type=Path, required=True, help="Directory for generated NPZ files")
    args = parser.parse_args()

    frame = inspect_volumes(args.volumes)
    print(frame.same_shape.value_counts().to_dict(), frame.orient.value_counts().to_dict())
    print((frame.ich_vox == 0).sum(), "scans with empty mask")
    print(frame.ich_cm3.describe().round(1).to_dict())
    print(frame.head(5).to_string())
    args.split_out.parent.mkdir(parents=True, exist_ok=True)
    split = make_split(frame, args.split_out)
    prepare_slices(args.volumes, args.out, split)


if __name__ == "__main__":
    main()
