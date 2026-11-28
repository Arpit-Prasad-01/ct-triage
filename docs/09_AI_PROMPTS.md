# 09 - AI ke liye ready prompts (Claude / GPT / Gemini)

## Header (har prompt ke upar ye paste karo)
```
Project: On-Device Emergency Head CT/MRI Triage (Team Tensor). Repo: ct-triage.
Pehle ye files padho: PROJECT_CONTEXT.md, docs/API_CONTRACT.md, shared/findings_registry.json, docs/10_PROGRESS_CHECKLIST.md.
Rules: contract mat todna; sirf mere directory me files likho; code simple English comments ke saath (students ke liye); har naye code ke saath test likho aur chalao; numbers kabhi invent mat karo; decision-support/research-prototype wording rakho.
Kaam ke baad checklist update karo.
```

## Prompts
**P2 - pipeline piece** (example: midline)
```
[Header]. Task: backend/app/pipeline/midline.py. Classical heuristic: brain mask -> per-slice ideal midline vs deep-structure centroid; mm using spacing; return flag + mm estimate labelled 'heuristic estimate'. Add pytest with a synthetic volume having a known shift. Run tests.
```
**P1 - training script**
```
[Header]. Task: ml/train_ich_cls.py for RSNA subset (+TBI-HemoCT). 3-channel windows (brain W80/L40, subdural W200/L80, bone W2800/L600), MobileNetV3, AMP, patient-wise split, budget flag, labels [any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural]. Export per contract section 11 (logits + features + cam.npy). Smoke-test with random tensors.
```
**P3 - Streamlit**
```
[Header]. Task: streamlit_app/ per contract: Analyze, Viewer (slice slider, window, overlay), Worklist, Catalog, Report (EN/HI/WhatsApp + PDF), Compare (volume over repeat scans). Mock mode from shared/mock/*.json. Test with Streamlit AppTest.
```
**P3 - website**
```
[Header]. Task: website/ per docs/05_WEBSITE_STRUCTURE.md. React+Vite+TS+Tailwind. Brain Explorer with inline SVG compartments from the registry, status badges, honest 'not covered yet'. Mock mode default. npm run build must pass; screenshot desktop+phone and fix layout.
```
**Docker**
```
[Header]. Task: Dockerfiles + docker-compose.yml for backend + Streamlit, OFFLINE=1, models mounted, non-root. Prove with docker-compose up (or explain if Docker not available).
```
**Report / PPT**
```
[Header]. Task: draft report section <N> from docs/08_REPORT_AND_PPT_GUIDE.md using docs/*.md. Use ONLY measured numbers from models/*.model_card.json; where missing write 'not measured yet'.
```
**Resume after a limit**
```
[Header]. Pichla chat limit se ruka. Checklist dekho, last-done padho, aur jo pending hai usse continue karo. Pehle 5 line me batao tum kya karoge.
```
