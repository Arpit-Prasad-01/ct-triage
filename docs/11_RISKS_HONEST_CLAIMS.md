# 11 - Risks aur honest claims

## Risks
| Risk | Kya karein |
|---|---|
| Segmentation masks ka data (RSNA me nahi) | Mask datasets request karo; fallback BHX-box pseudo-masks ("pseudo-labels"); chhote asli test set par Dice |
| Midline shift: CQ500 me sirf 65 positives | Heuristic + flag; weak numbers honestly report |
| Layer 2 data chhota / ek hospital / 2D | "screening-level" badge; domain shift likho |
| ASPECTS ka validated data nahi | "estimate - not validated"; hemorrhage numbers se SLM ASPECTS nahi nikaal sakta |
| Dataset-identity shortcut | Har multi-class model ek dataset ke andar; test doosre par |
| TBI-HemoCT epidural augmented | Augmented par evaluate nahi |
| RSNA licence | Repo/hosted demo me data nahi |
| Latency claim | 30-slice + realistic 200-slice; FP32 vs INT8; actual numbers |
| SLM bhaari/hallucination | Template pehle; SLM optional; schema validation + fallback |
| Hosted free-tier limits | Verify; laptop + tunnel + recording backup |
| Limit (Claude/Gemini) | `PROJECT_CONTEXT.md` + checklist se resume |
| Time kam | Tiers: must -> should -> bonus (registry `tier`); bonus chhodna fine |

## Jo claim KABHI nahi karna
- "Radiologist se behtar", "diagnosis", "clinically validated", "FDA/CDSCO approved".
- "Brain ka har part cover" -> "compartment-wise coverage".
- Bina measure kiye accuracy/latency numbers.
- Hospital data bina permission; AI-generated/Google images ko test data banana.

## Jo claim kar sakte ho
- Offline, free/open-source, CPU, explainable, Hindi+English, CT+MRI ek platform, compartment-wise coverage.
- CQ500 (Indian data) par external validation (jo measure ho).
- "Research prototype for decision support."
