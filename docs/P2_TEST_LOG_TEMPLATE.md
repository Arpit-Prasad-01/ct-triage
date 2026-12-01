# P2 test-log template

Use this file for future runs. Synthetic ONNX tests are not real-model validation.

| Date | Command | Result/output | Evidence type | Notes |
|---|---|---|---|---|
| PENDING | `pytest -q backend/tests/test_ct_ich_seg.py` | PENDING | Synthetic ONNX | Does not validate a real checkpoint. |
| PENDING | `python ml/compare_seg_preprocessing.py --input-npy <path>` | PENDING | Controlled comparison | Input path must be supplied by the operator. |
| PENDING | `python backend/benchmarks/benchmark_ct_ich_seg.py --model-dir <path> --input-npy <path>` | PENDING | Benchmark | 30/200 slice runs require enough input slices and a real model. |
| PENDING | `pytest -q backend` | PENDING | Repository tests | Record exact output. |

Real ct_ich_seg model testing: **PENDING / model unavailable in Git**.
Real patient-data testing: **NOT TESTED**.
Full-pipeline target-CPU timing: **PENDING**.
SLM bounded phrase-ID gate rate: **NOT RUN**; offline generation time: **NOT RUN**.
Real failure-gallery review: **PENDING**.
