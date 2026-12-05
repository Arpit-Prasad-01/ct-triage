# Testing

## Automated tests

```powershell
python -m pytest backend/tests -q
```

Last full run: **79 passed, 3 warnings** (deprecation warnings only). Areas covered: DICOM sorting and HU conversion, API and case routes, account isolation, and test-pack result matching.

## Test pack runner

`scripts/run_testpack.py` runs a pack of cases through the pipeline offline and writes a results file.

```powershell
python scripts/run_testpack.py --pack <pack> --out <results>
```

See `TESTPACK.md` for the pack format.

## Real-data smoke tests (CQ500)

| Case | Slices | Time | Output |
|---|---|---|---|
| case01 | 30 | 2,588 ms | URGENT, 9 positive findings |
| case02 | 36 | 5,739 ms | URGENT, 7 positive findings |

Ground truth for these two studies is unknown, so they show that the pipeline runs end to end. They are not an accuracy measurement.

## Invalid input

A single slice, a non-DICOM text file and a corrupt DICOM file are rejected with a clear error.

## Test data policy

DICOM files stay on local machines and are never committed or deployed. Use only de-identified data whose licence allows it (CQ500, RSNA 2019 and similar). See `DATASETS_AND_SCOPE.md`.

## Not yet covered

- Chest CT as wrong input
- Window equivalence for multi-disease DICOM input
- Real Google login in a browser
- Full browser end-to-end run after the latest auth and segmentation changes
