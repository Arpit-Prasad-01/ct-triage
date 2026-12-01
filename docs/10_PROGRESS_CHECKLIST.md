# 10 - Progress checklist (roz tick karo)

Team: P1 = ________ (ML) | P2 = ________ (pipeline + testing) | P3 = ________ (app + website + deploy)
Mentor: ________ | Presentation window (email): 3rd-7th Dec (tentative) | Final slot: ________

## Shared
- [ ] Repo access teeno ko; branches p1-ml / p2-pipeline / p3-app
- [ ] Demo mode laptop par chalta hai (`make dev`)
- [ ] Data access requests: RSNA(Kaggle) / PhysioNet CT-ICH / INSTANCE / APIS / MSLesSeg / IEEE DataPort
- [ ] Report prescribed-format file mili aur map hua

## P1 - ML
- [x] Data audit + data card + patient-wise splits (MRI split not fixed: 276 byte-identical test files in train; aHash<=10 near-duplicates 1874 of 2414)
- [x] ICH classifier trained + val AUC (val mean 0.914; RSNA test any 0.962)
- [x] CQ500 external test (any AUC 0.882, target 0.90 missed; 471 scans)
- [x] NeuroVision 5-class (infarct / hydrocephalus / fracture) (own re-split; screening/demo only)
- [x] Segmentation (masks ya pseudo-masks) + Dice (experimental/demo only; test mean Dice 0.493 on 12 scans, below 0.70 target; CT-108 almost fully missed)
- [ ] CT tumor + MRI tumor (MRI trained, demo/screening only; CT tumor: NOT DONE, no data, IEEE needs subscription)
- [ ] Bonus: dementia demo-only; MS and PHE skipped
- [ ] ONNX + CAM + INT8 + latency table (ONNX + CAM done for 3 models; latency measured: FP32 ~29 ms per 30 slices on Core 5 210H, target 500 ms met; INT8 was slower and its accuracy is NOT checked, use FP32) (seg: ONNX exported, parity passed at batch 1, 2, 5, 30; seg latency not measured)
- [ ] model_cards me final numbers; registry updated: 6 ICH classifier = screening, ct_ich_seg = demo-only

## P2 - Pipeline / safety / testing
- [x] DICOM read + anonymise + HU
- [x] Preprocess (3 windows; ICH pipeline-vs-training compare done on 66 slices, input max abs diff ~0.028; multidisease DICOM-vs-JPG equivalence UNKNOWN; paired diff tool added, real paired data NOT RUN; raw HU/255 evidence documented)
- [x] Input guard + tests
- [x] Metrics (volume etc.; no mask/spacing means no guessed volume)
- [x] Midline / mass effect (midline heuristic estimate only; mass effect NOT BUILT, registry demo-only; label rule = at least 2 of 3 radiologists (reads.csv); 2-study smoke check: 1 negative correct, 1 positive missed (1.43 mm estimate vs 5.0 mm threshold), cause UNKNOWN; 491-study evaluation NOT RUN, DICOM not available)
- [x] CAM explain / overlays (attention heatmap, not segmentation)
- [x] Urgency policy (safe YAML parser; placeholder thresholds; multidisease findings (infarct, fracture, hydrocephalus) go to REVIEW with a window-unverified warning; 65 tests pass)
- [x] Note EN/HI/WhatsApp (+ SLM optional); bounded phrase-ID gate + mocked unsafe-prose regressions done; real local-model gate rate NOT RUN
- [x] ASPECTS estimate (experimental label; score remains null)
- [ ] Real ONNX models integrated; e2e demo pack (dummy ONNX tests pass; real ICH ONNX smoke run on 2 CQ500 studies; full analyze() ~1.6-4.7 s per 30 slices; demo pack e2e NOT RUN, API not built yet)
- [x] Test log updated: 65 passed, 2 warnings (repo root); failure gallery built from 3 real cases (ICH false positive, midline miss, multidisease window unverified), clinician review NOT DONE; offline test done; local SLM gate rate NOT RUN
- [x] Docker offline static checklist executed; runtime egress/build verification UNKNOWN/NOT RUN
- [ ] Segmentation orientation check (tool added; real DICOM+seg output NOT RUN; integration unchanged)

## P3 - App / website / deploy / docs
- [ ] FastAPI routes per contract
- [ ] Streamlit app (all pages)
- [ ] Website (Home, Explorer, Analyze, Catalog, How, Team) + live URL
- [ ] PDF referral (Hindi OK)
- [ ] Docker offline
- [ ] Hosted demo + backup recording
- [ ] README + screenshots
- [ ] Report + PPT final

## Final
- [ ] Mock viva (har member poora flow explain kare)
- [ ] Acceptance checklist (`06_TESTING_VALIDATION.md` E)

## Last done (har session ke baad 2 line)
- 29-11-2026 - P1 - data audit, ICH train + RSNA test + CQ500 external test, NeuroVision + MRI train, data card, eval scripts pushed - agla: INT8 + latency, segmentation decision
- 29-11-2026 - P1 - note: MRI test has 276 duplicate files from train (optimistic); CT tumor data not accessible
- 02-12-2026 - P2 - registry: ct_mass_effect, ct_tumor, ct_phe set demo-only (no trained model); docs fixed (example status screening, note is template-generated) - agla: seg orientation check, seg latency, P3 handoff
