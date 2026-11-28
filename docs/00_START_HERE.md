# 00 - Yahan se shuru karo

## Padhne ka order
1. `PROJECT_CONTEXT.md` (2 min): project ka ek-page saar.
2. `docs/01_PROBLEM_MARKET.md`: problem + market + gap (presentation ka base).
3. `docs/02_SCOPE_COVERAGE_DATA.md`: kaun si bimari, kaun sa data, licence, status.
4. `docs/03_ARCHITECTURE.md`: system kaise bana hai, kya kahan chalega, tech stack.
5. `docs/04_IMPLEMENTATION_A_TO_Z.md`: **asli kaam**: har person ke steps.
6. `docs/05_WEBSITE_STRUCTURE.md`, `06_TESTING_VALIDATION.md`, `07_DEPLOYMENT.md`.
7. `docs/08_REPORT_AND_PPT_GUIDE.md`: report + PPT + demo + viva.
8. `docs/09_AI_PROMPTS.md`: Claude/GPT/Gemini ko dene ke ready prompts.
9. `docs/10_PROGRESS_CHECKLIST.md`: roz tick karo.
10. `docs/11_RISKS_HONEST_CLAIMS.md`, `docs/12_SOURCES.md`.

## 5-din ka frame (blocks)
Block ka order tum badal sakte ho. Jo kaam GPU par training ka hai (P1), wo background me chalta rehta hai jab baaki log doosra kaam karte hain.

| Block | P1 (ML) | P2 (pipeline + safety + testing) | P3 (app + website + deploy) |
|---|---|---|---|
| 1 | Data access + download, data audit, ICH classifier training shuru | Contract finalise, preprocessing, input guard, metrics, midline | Repo setup, backend skeleton demo-mode me, website skeleton |
| 2 | ICH classifier + NeuroVision 5-class pura, CQ500 external test | Urgency, report/note (EN/HI), CAM explain, unit tests | Streamlit viewer, website Explorer + Catalog |
| 3 | Segmentation, MRI tumor, CT tumor, (dementia, MS), ONNX + INT8 | Real models jodna, SLM (optional), ASPECTS estimate, e2e tests | Analyze page API se jodna, PDF export, worklist |
| 4 | Latency benchmark, results tables | Wrong-input tests, offline test, failure gallery | Docker, hosted demo, screenshots |
| 5 | Final numbers model cards me | Final test log | Report, PPT, README, demo recording, rehearsal |

Hospital/scan-centre check sirf tab jab written permission mile aur time bache; nahi to "future validation" likho (dekho `06_TESTING_VALIDATION.md`).

## Rules
- Contract (`docs/API_CONTRACT.md`) todo mat; badalna ho to teeno ko batao.
- Har din ke end me checklist update + git commit + push.
- Branch: `main` stable, har person apni branch (`p1-ml`, `p2-pipeline`, `p3-app`), PR/merge din me ek baar.
