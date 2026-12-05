# CT-Triage test pack

Run from the repository root in PowerShell:

```powershell
.venv\Scripts\python scripts\run_testpack.py --pack .\testpack --out "$env:TEMP\ct-triage-testpack"
```

The pack folder contains `set_A\<case_id>\`, `set_B\<case_id>\`, and `expected.csv`. Each case folder may contain all input files for that case. The runner calls `analyze(files, modality="auto")`, never makes a network call, and writes per-case JSON plus `TESTLOG.csv`, `summary.md`, and `failure_gallery.md` to `--out` (outside the repository by default).

`expected.csv` columns:

- `case_id`: case-folder name.
- `set`: `set_A` or `set_B` folder.
- `source_dataset`: source label supplied by the test-pack owner.
- `num_slices`: expected-pack metadata; the runner does not invent or recalculate it.
- `expected`: `any_ich=0/1`, subtype keys such as `subdural=0/1`, `UNKNOWN`, or an expected error marker.
- `notes`: pack-owner notes.

`TESTLOG.csv` keeps the same input columns and adds `actual`, `match`, and a short result string containing positive finding IDs, urgency, total latency, and warnings. `UNKNOWN` stays `UNKNOWN`; it is not converted to MATCH or MISMATCH. Input errors are recorded as `ERROR: <type>: <short message>` and do not stop later cases.

The summary explicitly reports that the sample size is small and is not a performance metric. Patient name, patient ID, and date of birth are never printed or saved; the runner checks result JSON before writing it.
