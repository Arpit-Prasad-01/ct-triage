# 10 - Progress checklist (roz tick karo)

Team: P1 = ________ (ML) | P2 = ________ (pipeline + testing) | P3 = ________ (app + website + deploy)
Mentor: ________ | Presentation window (email): 3rd-7th Dec (tentative) | Final slot: ________

## Shared
- [ ] Repo access teeno ko; branches p1-ml / p2-pipeline / p3-app
- [ ] Demo mode laptop par chalta hai (`make dev`)
- [ ] Data access requests: RSNA(Kaggle) / PhysioNet CT-ICH / INSTANCE / APIS / MSLesSeg / IEEE DataPort
- [ ] Report prescribed-format file mili aur map hua

## P1 - ML
- [ ] Data audit + data card + patient-wise splits
- [ ] ICH classifier trained + val AUC
- [ ] CQ500 external test
- [ ] NeuroVision 5-class (infarct / hydrocephalus / fracture)
- [ ] Segmentation (masks ya pseudo-masks) + Dice
- [ ] CT tumor + MRI tumor
- [ ] Bonus: dementia (demo-only), MS, PHE (ya "skipped")
- [ ] ONNX + CAM + INT8 + latency table
- [ ] model_cards me final numbers; registry status updated

## P2 - Pipeline / safety / testing
- [ ] DICOM read + anonymise + HU
- [ ] Preprocess (3 windows)
- [ ] Input guard + tests
- [ ] Metrics (volume etc.)
- [ ] Midline / mass effect
- [ ] CAM explain / overlays
- [ ] Urgency policy
- [ ] Note EN/HI/WhatsApp (+ SLM optional) + schema validity rate
- [ ] ASPECTS estimate (experimental label)
- [ ] Real ONNX models integrated; e2e demo pack
- [ ] Test log + failure gallery + offline test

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
- (date/time) - who - kya kiya - agla step
