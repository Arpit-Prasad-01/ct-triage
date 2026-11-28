# 08 - Report, PPT, Demo aur Viva

## College email ki requirements (3rd-7th Dec, tentative)
Project 100% complete + deployed; mentor se weekly updates; **prescribed report format** (attached file ko strictly follow); report panel evaluate karega (marks); har member ko poora project aana chahiye; GitHub repo (source, README, docs).

## Report skeleton (email ke sections)
| Section | Isme kya | Kaun likhe |
|---|---|---|
| 1. Introduction + objectives | problem, motive, objectives table (AUC, Dice, latency, valid-note rate, offline) | P3 |
| 2. Problem statement + proposed solution | `01_PROBLEM_MARKET.md` se, gap, differentiators | P3 |
| 3. Architecture + methodology | pipeline, modules, data flow, models, midline, CAM, note | P2 (+P1 models) |
| 4. Technologies + tools | stack table, versions | P3 |
| 5. Implementation + screenshots | app, website, PDF, Docker, hosted | P3 |
| 6. Results + outcomes | metrics tables (internal + CQ500), Dice, latency, failure cases, test log | P1 + P2 |
| 7. Conclusion + future scope | vessels CTA/MRA, lobe-wise localisation, PACS/DICOMweb, ASPECTS validation, clinical validation, CDSCO | sab |
| 8. References | `12_SOURCES.md` | P3 |
Prescribed format file mile to uska heading/numbering/margin follow karo (is skeleton ko uske upar map karo).

## PPT outline (18 slides)
1 Title + team | 2 Problem | 3 India context | 4 Existing solutions + gap | 5 Our solution | 6 Architecture | 7 Brain coverage map (compartment-wise) | 8 Data + licences | 9 Models + methods | 10 App + website screenshots | 11 Results (numbers model_cards se) | 12 Safety/privacy/ethics | 13 Testing + validation | 14 Team roles | 15 Limitations + future scope | 16 Conclusion | 17 References | 18 Q&A.
Rule: result slide par sirf **measured** numbers. Kuch na mile to "not measured" likho.

## Demo script (3-4 cases, ~4 min)
1. Normal case -> "no positive finding (not a clearance)".
2. Subdural + midline shift -> CRITICAL, heatmap, volume, EN/HI note, PDF.
3. Multi-finding (bleed + fracture/hydrocephalus) -> status badges.
4. MRI tumor -> "assistive" label; ya galat input (chest CT) -> error code.
5. Website Brain Explorer: compartment click -> coverage + "not covered yet".
Backup: screen recording.

## Viva / Q&A (honest short answers)
- **Qure/Aidoc already hain, hum kya naya?** Offline, free/open, explainable, Hindi+English, CT+MRI ek platform, Indian data par external test. Accuracy me unse behtar hone ka claim nahi.
- **Accuracy kitni?** Measured numbers model_cards se; CQ500 external. Chhote datasets par screening-level.
- **Radiologist ko replace?** Nahi; decision support; raat ko jab radiologist nahi hota.
- **SLM kyun?** Sirf shabd likhta hai; numbers code se; invalid ho to template fallback.
- **HU kya hai? 3 windows kyun?** Hounsfield Unit CT density; brain/subdural/bone alag cheezein dikhate hain.
- **Dice / AUC?** Dice = mask overlap; AUC = classifier ranking quality.
- **ASPECTS?** Stroke ka CT score; hamara sirf experimental estimate, validated nahi.
- **Segmentation data?** RSNA me masks nahi; mask datasets ya BHX-box pseudo-labels (clearly labelled).
- **MRI scope?** Assistive modules (tumor etc.); dementia demo-only; emergency triage CT par.
- **Clinical validation?** Nahi hui; future work, permission + radiologist ground truth ke saath.
- **Privacy?** Offline, anonymise, no logs of metadata, delete endpoint.
- **Limitations?** Small/single-source data, domain shift, vessels aur lobe-wise localisation nahi, hosted demo me SLM nahi.
- **Licences?** RSNA non-commercial/no redistribution; CC BY datasets attribution ke saath.
