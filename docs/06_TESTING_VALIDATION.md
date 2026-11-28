# 06 - Testing aur Validation

## A. Test matrix
| Test | Kya check | Kaise |
|---|---|---|
| Unit | preprocess (HU/windows), guard, volume, midline (known shift), urgency policy, note schema | `pytest backend/tests` |
| Model | AUC, sens/spec (+95% CI), Dice, confusion matrix per finding; internal + CQ500 external | `ml/eval_*.py` -> model_card |
| End-to-end | Demo pack ke sab cases: upload -> result -> PDF; expected output saath | script + manual |
| Galat input | non-DICOM, chest CT, MRI as CT, 1 slice, bahut badi file, corrupt file -> sahi error code | tests |
| Performance | CPU latency: 30-slice (synopsis target < 500 ms) + 200-slice realistic; FP32 vs INT8 | `benchmark_latency.py` |
| Note reliability | >= 95% valid JSON (target); fallback kaam kare | 100 runs |
| Offline | Network band: poora flow chale, 0 outbound calls | Docker, network off |
| Privacy | logs me patient info nahi; metadata anonymised; delete endpoint | review + test |
| UI | Streamlit AppTest; website build + screenshots desktop/phone | automated + manual |
| Cross-device | Hosted demo phone + doosre laptop par | manual |

## B. Metrics kaise report karein
- Har finding: n positives/negatives, AUC, sensitivity, specificity (threshold likho), 95% CI (bootstrap).
- Study-level aggregation rule likho (max / top-k mean).
- External (CQ500) alag table me. Chhote datasets par "screening-level, single-source" likho.
- Targets (synopsis): AUC >= 0.90 hemorrhage; Dice >= 0.70; valid JSON >= 95%; < 500 ms / 30 slices. **Miss ho to bhi actual numbers honestly likho.**
- Failure gallery: 6-10 galat cases (chhota bleed, artefact, calcification jaisa false positive), kyun fail hua.

## C. "Real hospital / scan centre check" (optional, permission ke saath)
Ye sirf tab jab sab ho: (1) mentor/HOD se written permission, (2) centre ki permission, (3) scans **anonymised** (naam/ID/DOB hataya), (4) radiologist ki report se compare. Nahi ho to report me **"future clinical validation"** likho.
Protocol:
1. Pehle mentor se pucho kaun si permission/ethics process chahiye (hospital policy + India ka data-protection law, DPDP Act 2023, check karo).
2. Scans anonymised copy me hi lo; kisi ko original data bahar mat bhejo; Docker offline version laptop par chalao.
3. Har case: tool output vs radiologist report: TP/FP/FN/TN table. n kam ho to percentage bada claim mat karo (jaise 9/10 ko "90% accuracy" mat bolo); counts + CI likho.
4. Findings ko radiologist se hi "ground truth" maano; tool ko clinically validated mat likho.
5. Data ko sirf is project ke liye, delete karo jab kaam khatam.

## D. Google / GPT se data uthana
- Google ke random CT/MRI images: **sirf UI demo** (licence check). Accuracy claim ke liye nahi.
- AI-generated (GPT) scans: test data nahi; model ko dhokha de sakte hain aur real nahi hote.
- Accuracy ke liye sirf public benchmark datasets (RSNA, CQ500, NeuroVision etc.) ya permission wale hospital data.

## E. Acceptance checklist (demo se pehle)
- [ ] 3-4 demo cases sahi chalte hain, expected output milta hai
- [ ] Galat input ka error saaf dikhta hai
- [ ] Har finding par status badge sahi (validated/screening/demo-only/experimental)
- [ ] Disclaimer har screen + PDF par
- [ ] Offline Docker clean machine par chalta hai
- [ ] Hosted link phone par khulta hai; backup recording ready
- [ ] Results table ke numbers model_cards se match karte hain
