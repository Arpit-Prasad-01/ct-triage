# On-Device Emergency Head CT/MRI Triage

Team Tensor (Team-125), GLA University Mathura, Mini-Project BCSJ0010.
Offline, privacy-first, explainable, Hindi + English **decision-support** platform for head CT (emergency triage) and brain MRI (assistive modules).

> Research prototype. Not a medical device. Not clinically validated. The treating physician confirms all findings.

## Naye ho? Yahan se
1. `PROJECT_CONTEXT.md`  2. `docs/00_START_HERE.md`  3. `docs/04_IMPLEMENTATION_A_TO_Z.md`

## Kya cover hota hai
Compartment-wise coverage (skull, meninges, brain tissue, ventricles, midline, pituitary) via CT + MRI. Status badge har finding par: validated / screening / demo-only / experimental. Details: `docs/02_SCOPE_COVERAGE_DATA.md`, `shared/findings_registry.json`.

## Repo
```
backend/        FastAPI + pipeline + modules (demo mode jab tak weights na hon)
streamlit_app/  clinician app
website/        React website (brain-structure based)
ml/             training / export / benchmark scripts
models/         ONNX + model cards (weights git-ignored)
shared/         registry, urgency policy, disclaimer, mock fixtures
docs/           A-to-Z guide
```

## Quick start (jab code skeleton aa jaye)
```
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
make dev      # backend http://localhost:8000/docs
make app      # Streamlit
make web      # website
make docker   # offline Docker
```

## Datasets aur licences
RSNA (non-commercial, no redistribution), CQ500, TBI-HemoCT/NeuroVision-CT/Mendeley (CC BY 4.0) etc. Poori list + warnings: `docs/02_SCOPE_COVERAGE_DATA.md`. Repo me patient data / RSNA data nahi.

## Team
Arpit Prasad Sharma, Eklavya Singh, Ashwin Sharma, Daksh Gautam. Mentor: ________
