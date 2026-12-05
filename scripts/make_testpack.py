"""Create or refresh a local CT-Triage test pack (see docs/TESTPACK.md).

Adds four synthetic bad-input cases, then lists every case folder under
set_A and set_B in expected.csv. Existing rows are kept. New real cases get
expected=UNKNOWN; edit the CSV only when the dataset provides a label.
Keep the pack folder outside the repository.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset

FIELDS = ["case_id", "set", "source_dataset", "num_slices", "expected", "notes"]


def _write_dicom(path: Path, body_part: str, z: int) -> None:
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = pydicom.uid.CTImageStorage
    meta.MediaStorageSOPInstanceUID = pydicom.uid.generate_uid()
    meta.TransferSyntaxUID = pydicom.uid.ExplicitVRLittleEndian
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.Modality = "CT"
    ds.BodyPartExamined = body_part
    ds.Rows = ds.Columns = 64
    ds.InstanceNumber = z + 1
    ds.ImagePositionPatient = [0, 0, z * 5]
    ds.PixelSpacing = [0.5, 0.5]
    ds.SliceThickness = 5
    ds.RescaleSlope = 1
    ds.RescaleIntercept = -1024
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 1
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.PixelData = np.full((64, 64), 1064, dtype=np.int16).tobytes()
    ds.save_as(str(path))


def _make_bad_cases(set_dir: Path) -> None:
    for name in ("bad_text", "bad_corrupt", "bad_single_slice", "bad_chest_ct"):
        (set_dir / name).mkdir(parents=True, exist_ok=True)
    (set_dir / "bad_text" / "notes.txt").write_text("this is not a scan\n", encoding="utf-8")
    (set_dir / "bad_corrupt" / "broken.dcm").write_bytes(b"\0" * 128 + b"DICM" + b"\xff" * 40)
    _write_dicom(set_dir / "bad_single_slice" / "slice.dcm", "HEAD", 0)
    for z in range(12):
        _write_dicom(set_dir / "bad_chest_ct" / f"slice_{z:02d}.dcm", "CHEST", z)


def build(pack: Path) -> list[dict[str, str]]:
    _make_bad_cases(pack / "set_A")
    (pack / "set_B").mkdir(parents=True, exist_ok=True)
    csv_path = pack / "expected.csv"
    known: dict[tuple[str, str], dict[str, str]] = {}
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8-sig") as stream:
            known = {(row["set"], row["case_id"]): row for row in csv.DictReader(stream)}
    rows = []
    for set_name in ("set_A", "set_B"):
        for case_dir in sorted(p for p in (pack / set_name).iterdir() if p.is_dir()):
            count = sum(1 for p in case_dir.iterdir() if p.is_file())
            if not count:
                print(f"skipped empty or nested folder: {set_name}/{case_dir.name}")
                continue
            row = known.get((set_name, case_dir.name))
            if row is None:
                bad = case_dir.name.startswith("bad_")
                row = {
                    "case_id": case_dir.name, "set": set_name,
                    "source_dataset": "synthetic" if bad else "UNKNOWN",
                    "num_slices": str(count), "expected": "ERROR" if bad else "UNKNOWN",
                    "notes": "bad input, should be rejected" if bad else "",
                }
            rows.append({key: row.get(key, "") for key in FIELDS})
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a local CT-Triage test pack")
    parser.add_argument("--pack", type=Path, required=True)
    args = parser.parse_args()
    rows = build(args.pack)
    print(f"{len(rows)} cases listed in {args.pack / 'expected.csv'}")


if __name__ == "__main__":
    main()
