# 10 - Progress checklist (roz tick karo)

Team: P1 = ________ (ML) | P2 = ________ (pipeline + testing) | P3 = ________ (app + website + deploy)
Mentor: ________ | Presentation window (email): 3rd-7th Dec (tentative) | Final slot: ________

## Shared
- [ ] Repo access teeno ko; branches p1-ml / p2-pipeline / p3-app
- [ ] Demo mode laptop par chalta hai (`make dev`)
- [ ] Data access requests: RSNA(Kaggle) / PhysioNet CT-ICH / INSTANCE / APIS / MSLesSeg / IEEE DataPort
- [ ] Report prescribed-format file mili aur map hua

## P1 - ML
- [x] Data audit + data card + patient-wise splits (MRI split not fixed: 276 test files also in train)
- [x] ICH classifier trained + val AUC (val mean 0.914; RSNA test any 0.962)
- [x] CQ500 external test (any AUC 0.882, target 0.90 missed; 471 scans)
- [x] NeuroVision 5-class (infarct / hydrocephalus / fracture) (own re-split; screening/demo only)
- [ ] Segmentation (masks ya pseudo-masks) + Dice
- [ ] CT tumor + MRI tumor (MRI trained, demo/screening only; CT tumor: no data, IEEE needs subscription)
- [ ] Bonus: dementia (demo-only), MS, PHE (ya "skipped")
- [ ] ONNX + CAM + INT8 + latency table (ONNX + CAM done for 3 models; latency measured: FP32 ~29 ms per 30 slices on Core 5 210H, target 500 ms met; INT8 was slower and its accuracy is NOT checked, use FP32)
- [ ] model_cards me final numbers; registry status updated

## P2 - Pipeline / safety / testing
- [x] DICOM read + anonymise + HU
- [x] Preprocess (3 windows; multidisease DICOM-vs-JPG equivalence UNKNOWN; paired diff tool added, real paired data NOT RUN; raw HU/255 evidence documented)
- [x] Input guard + tests
- [x] Metrics (volume etc.; no mask/spacing means no guessed volume)
- [x] Midline / mass effect (heuristic estimate only; CQ500 label format descriptor added; label schema/evaluation UNKNOWN/NOT RUN)
- [x] CAM explain / overlays (attention heatmap, not segmentation)
- [x] Urgency policy (safe YAML parser; placeholder thresholds)
- [x] Note EN/HI/WhatsApp (+ SLM optional); bounded phrase-ID gate + mocked unsafe-prose regressions done; real local-model gate rate NOT RUN
- [x] ASPECTS estimate (experimental label; score remains null)
- [ ] Real ONNX models integrated; e2e demo pack (dummy ONNX tests pass; real weights pending)
- [x] Test log updated: 58 passed, 2 warnings; offline test done; failure gallery generator exists but real anonymised failures NOT RUN; local SLM gate rate NOT RUN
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
