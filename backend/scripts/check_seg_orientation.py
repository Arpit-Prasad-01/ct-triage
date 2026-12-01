"""Check DICOM/segmentation geometry without claiming orientation resolution.

Input is one DICOM file and a 3-D NumPy segmentation output. Candidate
transpose/flip operations are listed only when shape-compatible. A training
reference or known landmark is required to choose among them, so status remains
UNKNOWN unless an explicit reference is supplied in a future change.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dicom", required=True)
    parser.add_argument("--seg", required=True, help="3-D .npy segmentation output")
    args = parser.parse_args()
    try:
        import pydicom
        ds = pydicom.dcmread(args.dicom, stop_before_pixels=True)
    except Exception as exc:
        raise SystemExit(f"NOT RUN: DICOM could not be read ({type(exc).__name__})")
    seg = np.load(args.seg, mmap_mode="r")
    if seg.ndim != 3:
        raise SystemExit("NOT RUN: segmentation output must be a 3-D .npy array")
    rows = int(getattr(ds, "Rows", -1))
    cols = int(getattr(ds, "Columns", -1))
    iop = getattr(ds, "ImageOrientationPatient", None)
    shape = tuple(int(x) for x in seg.shape)
    candidates = []
    for operation in ("identity", "flip_slice", "flip_row", "flip_column", "transpose_row_column", "transpose_then_flip_row", "transpose_then_flip_column"):
        transformed = shape
        if operation in {"transpose_row_column", "transpose_then_flip_row", "transpose_then_flip_column"}:
            transformed = (shape[0], shape[2], shape[1])
        if transformed[1:] == (rows, cols):
            candidates.append(operation)
    print(json.dumps({
        "status": "UNKNOWN",
        "reason": "A single DICOM and mask geometry cannot establish training-view orientation; no reference landmark/orientation mapping was supplied.",
        "dicom_rows_columns": [rows, cols],
        "seg_shape": list(shape),
        "image_orientation_patient_present": iop is not None,
        "shape_compatible_candidate_operations": candidates,
        "patient_metadata_output": "none",
        "integration": "NOT RUN; segmentation is not integrated",
    }, indent=2))


if __name__ == "__main__":
    main()
