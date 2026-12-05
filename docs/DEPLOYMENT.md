# Deployment

## Run locally (real inference)

```powershell
# Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
$env:AGG = "max"
$env:CORS_ORIGINS = "http://localhost:5173"
python -m uvicorn app.main:app --app-dir backend --port 8000

# Website (second terminal)
cd website
npm install
$env:VITE_MOCK = "0"
$env:VITE_API_BASE = "http://localhost:8000"
npm run dev
```

ONNX weights are not in the repository. Place them in `models/`.

## Public demo on Vercel (demo mode)

| Setting | Value |
|---|---|
| Root directory | `website` |
| Build command | `npm run build` |
| Output directory | `dist` |
| Environment variable | `VITE_MOCK=1` |

`website/vercel.json` rewrites every path to `index.html` so deep links work. In demo mode analysis shows bundled sample results. Sign-in still calls a backend, so pages behind the login are not reachable on a static host yet. Real DICOM inference runs on the local backend.

A separately hosted backend is not supported with the current cookie settings: cross-site cookies with `SameSite=Strict` do not work. Use the same origin or a same-site setup if the backend is ever hosted.

## Environment variables

The backend reads process environment variables. It does not load a `.env` file by itself; `.env.example` is a reference list.

| Variable | Meaning |
|---|---|
| `DEMO_MODE` | `auto` uses demo outputs only for modules without weights |
| `OFFLINE` | `1` blocks outbound network except localhost |
| `SLM_ENABLED` / `SLM_MODEL` | Optional local language-model note (template fallback always available) |
| `DATA_DIR`, `MODELS_DIR` | Storage and model locations |
| `AGG` | Slice-to-study aggregation: `max` or `topk_mean` |
| `CORS_ORIGINS` | Allowed website origins |
| `VITE_API_BASE`, `VITE_MOCK` | Website: backend URL and demo mode |

## Before any real deployment

Use a stable session secret, HTTPS, correct allowed origins, secure cookies, persistent private storage, rate limiting and a privacy review. Do not accept real patient uploads on a public instance.
