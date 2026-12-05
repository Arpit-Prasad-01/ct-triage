<div align="center">

```text
 ██████╗████████╗      ████████╗██████╗ ██╗ █████╗  ██████╗ ███████╗
██╔════╝╚══██╔══╝      ╚══██╔══╝██╔══██╗██║██╔══██╗██╔════╝ ██╔════╝
██║        ██║   █████╗   ██║   ██████╔╝██║███████║██║  ███╗█████╗
██║        ██║   ╚════╝   ██║   ██╔══██╗██║██╔══██║██║   ██║██╔══╝
╚██████╗   ██║            ██║   ██║  ██║██║██║  ██║╚██████╔╝███████╗
 ╚═════╝   ╚═╝            ╚═╝   ╚═╝  ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝
```

# CT-Triage AI

### On-device emergency head CT/MRI triage support
*Where emergency imaging meets private, explainable AI. Built by students at GLA University, Mathura.*

![Status](https://img.shields.io/badge/STATUS-RESEARCH%20PROTOTYPE-orange?style=for-the-badge)
![Clinical](https://img.shields.io/badge/CLINICAL%20USE-NOT%20VALIDATED-red?style=for-the-badge)
![Tests](https://img.shields.io/badge/TESTS-79%20PASSED-brightgreen?style=for-the-badge)

![Python](https://img.shields.io/badge/PYTHON-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FASTAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![ONNX](https://img.shields.io/badge/ONNX%20RUNTIME-005CED?style=for-the-badge&logo=onnx&logoColor=white)
![React](https://img.shields.io/badge/REACT-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TYPESCRIPT-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![License](https://img.shields.io/badge/LICENSE-MIT-blue?style=for-the-badge)

**[Live demo](#live-demo)** | **[How it works](#how-it-works)** | **[Results](#results-measured)** | **[Getting started](#getting-started)** | **[Limitations](#limitations)**

</div>

> **Research and education only.** This is not a medical device and has not been clinically validated. It does not provide a diagnosis. Every result must be reviewed by a radiologist or doctor.

---

## About

In emergencies, head CT scans queue up and a dangerous finding such as intracranial hemorrhage can wait behind normal scans. CT-Triage AI reads a head CT (DICOM) study, flags possible findings, suggests an urgency level and drafts a PDF note for a clinician to review. Models run locally through ONNX Runtime, so images do not have to leave the machine.

## Table of contents

[Live demo](#live-demo) | [Screenshots](#screenshots) | [Features](#features) | [How it works](#how-it-works) | [Results](#results-measured) | [Tech stack](#tech-stack) | [Repository structure](#repository-structure) | [Getting started](#getting-started) | [Testing](#testing) | [Documentation](#documentation) | [Datasets](#datasets-and-licences) | [Limitations](#limitations) | [Team](#team) | [License](#license)

## Live demo

**Website:** https://ct-triage.vercel.app (demo mode, sample results); real inference runs on a local backend (see [Getting started](#getting-started)).

## Screenshots

Taken from the website in demo mode. Results shown are bundled sample data, not model output.

| Home | Demo result |
|---|---|
| ![Home page](docs/screenshots/home.jpg) | ![Demo analysis result](docs/screenshots/result.jpg) |

| Analyze | Brain explorer |
|---|---|
| ![Analyze page with demo cases](docs/screenshots/analyze.jpg) | ![Brain explorer](docs/screenshots/explorer.jpg) |

## Features

| Area | What it does |
|---|---|
| Input safety | Accepts DICOM; rejects single slices, non-DICOM and corrupt files with a clear error |
| Classification | Hemorrhage (any plus five subtypes) and multi-finding CT; MRI tumor classes |
| Urgency | Rule-based urgency level from model outputs, with a template-written note |
| Viewer | Slice slider, brain / subdural / bone windows, zoom |
| Segmentation | Experimental hemorrhage overlay (opt-in display, never affects urgency) |
| Accounts | Google and email login, per-account case history |
| Report | Downloadable and printable PDF with a safety statement |

## How it works

```mermaid
flowchart LR
    A[DICOM upload] --> B[Input guard]
    B --> C[Decode and HU rescale]
    C --> D[CT windowing]
    D --> E[ONNX models]
    E --> F[Urgency policy]
    F --> G[Template note]
    G --> H[(Case storage)]
    H --> I[Slice viewer]
    H --> J[PDF report]
```

Models use a MobileNetV3-small backbone with a single linear head, trained in PyTorch and exported to ONNX (FP32 plus INT8 variants). FP32 results are the accuracy evidence.

## Results (measured)

| Model | Dataset | Result | Reading it honestly |
|---|---|---|---|
| Hemorrhage | RSNA 2019 test (5,285 slices) | AUC 0.962 | Internal, slice-level |
| Hemorrhage | CQ500 external (471 studies) | AUC 0.882, specificity 0.197 | Target 0.90 missed; many false alarms |
| Segmentation | Seg-CQ500 (12 test scans) | Dice 0.493 | Target 0.70 missed; experimental |
| Multi-disease CT | NeuroVision | Accuracy 98.8% | Internal; patient IDs unavailable, leakage possible |
| MRI tumor | Mendeley v5 | Accuracy 95.5% | Train/test overlap found; not independent |
| CT tumor | none | Not trained | No licensed data accessed |

Latency target (30-slice CPU pipeline under 500 ms) was missed. Two real CQ500 smoke tests took 2.6 s and 5.7 s.

## Tech stack

| Layer | Technology |
|---|---|
| ML | PyTorch (training), ONNX / ONNX Runtime (inference) |
| Backend | FastAPI, pydicom, server-side PDF generation |
| Website | React, TypeScript, Vite, three.js |
| Auth | Signed-cookie sessions, scrypt hashing, Google ID-token verification |
| Hosting | Vercel (website), local backend for real inference |

## Repository structure

```text
ct-triage/
├── backend/
│   ├── app/
│   │   ├── api/            REST endpoints
│   │   ├── pipeline/       input guard, DICOM, windowing, urgency, notes
│   │   ├── modules/        one wrapper per ONNX model
│   │   ├── demo/           synthetic demo data
│   │   ├── auth.py         sign-in and sessions
│   │   └── main.py         application entry point
│   ├── tests/              pytest suite
│   ├── benchmarks/         latency scripts
│   └── scripts/            evaluation and check scripts
├── website/
│   └── src/
│       ├── pages/          app screens
│       ├── components/     UI building blocks
│       └── lib/            API client, auth, theme, language
├── ml/                     training, evaluation, ONNX export
├── models/                 model cards and metrics (weights not committed)
├── shared/                 findings registry, urgency policy, disclaimer
├── scripts/                test pack runner
└── docs/                   project documentation
```

## Getting started

```powershell
# 1. Backend (Windows PowerShell, from the repository root)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
$env:AGG = "max"                  # matches the reported evaluation
$env:CORS_ORIGINS = "http://localhost:5173"
# Place ONNX weights in models/ (not included in the repo)
python -m uvicorn app.main:app --app-dir backend --port 8000

# 2. Website (second terminal)
cd website
npm install
$env:VITE_MOCK = "0"
$env:VITE_API_BASE = "http://localhost:8000"
npm run dev
```

## Testing

```powershell
python -m pytest backend/tests -q
python scripts/run_testpack.py --pack <pack> --out <results.csv>
```

79 backend tests passed in the last full local run, including account isolation. See [docs/TESTING.md](docs/TESTING.md).

## Documentation

| Topic | File |
|---|---|
| Architecture and data flow | [ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Backend file-by-file guide | [BACKEND_GUIDE.md](docs/BACKEND_GUIDE.md) |
| API contract | [API_CONTRACT.md](docs/API_CONTRACT.md) |
| Testing | [TESTING.md](docs/TESTING.md), [TESTPACK.md](docs/TESTPACK.md) |
| Deployment | [DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| Limitations and honest claims | [LIMITATIONS.md](docs/LIMITATIONS.md) |
| Problem and market | [PROBLEM_AND_MARKET.md](docs/PROBLEM_AND_MARKET.md) |
| Datasets and scope | [DATASETS_AND_SCOPE.md](docs/DATASETS_AND_SCOPE.md) |
| Sources | [SOURCES.md](docs/SOURCES.md) |

## Datasets and licences

RSNA 2019 (non-commercial, no redistribution), CQ500, Seg-CQ500 (Zenodo 8063221), NeuroVision CT and Mendeley MRI. Licence details are in [DATASETS_AND_SCOPE.md](docs/DATASETS_AND_SCOPE.md). **No patient data, DICOM files or model weights are stored in this repository.**

## Limitations

External hemorrhage specificity is low. Segmentation is experimental (Dice 0.493). MRI metrics are not independent. CT tumor is not trained. Midline is a heuristic. The CAM overlay, repeat-scan comparison are not verified. Email verification, password recovery and rate limiting are incomplete. The hosted demo cannot analyse uploaded files. The PDF is English only.

## Team

| Member |
|---|
| Arpit Prasad Sharma |
| Eklavya Singh |
| Ashwin Sharma |
| Daksh Gautam |

Team Tensor (Team 125), B.Tech CSE (AI & ML), GLA University, Mathura. Project code BCSJ0010.

## License

MIT. See [LICENSE](LICENSE).
