# PROJECT_CONTEXT.md - naye AI chat me ye file paste/attach karo

> Limit khatam ho jaye (Claude / Gemini / GPT) to naya chat kholo, ye file + `docs/10_PROGRESS_CHECKLIST.md` + `docs/API_CONTRACT.md` do, aur bolo: "Context padho, checklist dekho, jo pending hai usse aage badho."

## 1. Project kya hai
- Naam: **On-Device Emergency Head CT/MRI Triage** (Team Tensor, Team-125), GLA University Mathura, 2nd Year B.Tech CSE-AIML, Mini-Project **BCSJ0010**.
- Members: Arpit Prasad Sharma, Eklavya Singh, Ashwin Sharma, Daksh Gautam. GitHub repo: `github.com/Arpit-Prasad-01/ct-triage`.
- Ek **offline, privacy-first, explainable, Hindi+English** decision-support platform. CT = emergency triage (bleed etc.), MRI = assistive modules (tumor etc.).
- Ye **research prototype** hai: decision support, medical device nahi, clinically validated nahi. "Radiologist se behtar" ya "diagnosis" kabhi mat likho.

## 2. Synopsis ke commitments (sab cover hone hain)
DICOM upload -> HU + Brain/Subdural/Bone windows -> INT8 ONNX (classification + segmentation) -> volume (cm3), slice depth, subtype probabilities, midline-shift flag -> JSON -> local SLM (Qwen2.5-3B/Phi-3-Mini via Ollama) for STAT note + ASPECTS estimate (JSON-schema validated) -> Streamlit viewer (masks, repeat-scan volume chart) + PDF referral -> FastAPI + SQLite + offline Docker.
Targets: 30-slice series < 500 ms on CPU; AUC >= 0.90 (hemorrhage); Dice >= 0.70; >= 95% valid JSON notes. Datasets: RSNA 2019 + CQ500.

## 3. Final scope (decision: CT + MRI dono, sab brain compartments)
- CT, 12 core outputs: bleed (any) + 5 subtypes (EPH, SDH, SAH, IPH, IVH), midline shift, mass effect, ischemic stroke, hydrocephalus, skull fracture, tumor. Plus: bleed segmentation + volume, ASPECTS **estimate** (experimental), perihematomal edema (bonus).
- MRI, 3 modules: tumor (glioma/meningioma/pituitary/no tumor), dementia stage (DEMO-ONLY), MS lesions (conditional on data licence).
- Not covered (future scope, no open data verified): vessels (aneurysm/CVT/AVM), abscess/calcification/atrophy on CT, lobe/brainstem-wise localisation.
- Source of truth: `shared/findings_registry.json`. Status badges: validated / screening / demo-only / experimental / not_covered.
- Wording: "**compartment-wise coverage**" (skull, meninges, brain tissue, ventricles, midline, pituitary). "Har part cover" ka claim mat karo.

## 4. Differentiators (vs Aidoc / Qure.ai qER / Annalise / Viz.ai etc.)
Offline + free/open-source + CPU, explainable (CAM heatmaps), Hindi+English notes + WhatsApp-style alert, confidence/"radiologist review" flag, priority worklist, external validation on Indian CQ500, CT+MRI in one platform, brain-structure based website.

## 5. Team constraints
- 3 working people, 5 din ka implementation plan (college email: final presentations 3rd-7th Dec, tentative). Project 100% working + **deployed** + GitHub README + report in prescribed format; har member poora project explain kar sake.
- Split: **P1 = ML models**, **P2 = pipeline + safety + testing**, **P3 = app + website + deploy + docs**. (4th member, agar ho: testing + report/PPT.)
- Kaun si person kaun hai: `docs/10_PROGRESS_CHECKLIST.md` me likho.

## 6. Data rules (important)
- RSNA: non-commercial, redistribute nahi. CQ500: public, licence stated nahi, re-host nahi. NeuroVision-CT, TBI-HemoCT, Mendeley MRI datasets: CC BY 4.0. Full table: `docs/02_SCOPE_COVERAGE_DATA.md`.
- Har multi-class model **ek hi dataset ke andar** train karo, test doosre dataset par (dataset-identity shortcut se bachne ke liye).
- Hospital se real scans sirf **written permission + anonymised** hone par. Google/GPT se uthaye images sirf UI demo ke liye, accuracy claim ke liye kabhi nahi.

## 7. User preferences (AI ko follow karna hai)
- Reply Hinglish me, concise, short answer first; technical terms English me.
- Kisi bhi doc/PDF/file banane se pehle pooch lo (jab tak explicitly na kaha ho). Koi timeline/date invent mat karo; sequence team decide karti hai.
- Jo cheez unclear ho, guess mat karo; pooch lo.

## 8. Kaise resume karein
1. `docs/10_PROGRESS_CHECKLIST.md` padho: kya done hai, kya pending.
2. Contract: `docs/API_CONTRACT.md`. Findings: `shared/findings_registry.json`.
3. Sirf apni person ki directory me kaam karo (P1: `ml/`, `models/`; P2: `backend/app/pipeline`, `backend/tests`; P3: `streamlit_app/`, `website/`, `Dockerfile`, `docs/`).
4. Kaam ke baad checklist tick karo aur "Last done" me 2 line likho.
