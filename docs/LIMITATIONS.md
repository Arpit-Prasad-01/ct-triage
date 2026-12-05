# Limitations and honest claims

## Measured results against targets

| Item | Target | Measured | Outcome |
|---|---|---|---|
| Hemorrhage AUC, CQ500 external (471 studies) | >= 0.90 | 0.882 | Missed |
| Hemorrhage specificity at the reported threshold, CQ500 | not set | 0.197 | Many false alarms expected |
| Segmentation Dice, Seg-CQ500 test (12 scans) | >= 0.70 | 0.493 | Missed; experimental |
| 30-slice CPU pipeline latency | < 500 ms | 2.6 s and 5.7 s on two real studies | Missed |
| Local language-model JSON validity | >= 95% | Not measured | Template notes are used instead |

Internal results: RSNA test AUC 0.962 (slice level). NeuroVision CT accuracy 98.8%, with patient IDs unavailable so leakage is possible. MRI tumor accuracy 95.5% is compromised: 276 byte-identical and 1,874 near-duplicate test images also appear in training, so it is not independent evidence.

## What is not done

- CT tumor classification: no licensed dataset was accessible.
- External evaluation for MRI and multi-disease models.
- INT8 accuracy parity (FP32 is the evidence).
- Live explainability overlay, repeat-scan comparison and reliable hemorrhage volume.
- Mass effect (no trained model); midline is a heuristic.
- Email verification, password recovery, rate limiting and server-side session revocation.
- Docker packaging.
- File upload on the hosted demo (it needs the local backend).
- The PDF is English only.

## What this project does not claim

It is not a diagnostic device, is not clinically validated, and is not better than a radiologist. Its output is a triage hint for a clinician to review.
