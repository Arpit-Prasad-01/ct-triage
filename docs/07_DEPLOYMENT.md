# 07 - Deployment

Email ki shart: project **properly deployed**, accessible, bina badi dikkat ke chale.

## 1. Offline hospital version (Docker)
- `docker-compose up --build`: backend (FastAPI) + Streamlit app, SQLite volume, `models/` mount.
- Env: `OFFLINE=1`, `DEMO_MODE=auto`, `SLM_ENABLED=0` (SLM chahiye to Ollama alag container/host par, model pehle se pulled).
- Offline test: network disable karke poora flow chalao; koi outbound call nahi honi chahiye.
- Min hardware (synopsis): multi-core x86-64 CPU, 8-16 GB RAM.

## 2. Hosted demo (panel ke liye public link)
| Option | Status (maine jo verify kiya) | Suggestion |
|---|---|---|
| Hugging Face Spaces | Free CPU 2 vCPU/16 GB, 50 GB non-persistent disk, sleep hota hai; HF docs ke hisaab se Docker/Gradio Spaces ke liye paid plan lag sakta hai; Static Spaces free | Website ke liye static theek |
| Streamlit Community Cloud / Render | Free-tier limits **verify nahi kiye** | Check karke decide karo |
| Laptop + public tunnel | Practical live-demo backup | Presentation din backup |
Hosted version me **template note** (SLM nahi), demo mode/synthetic + CC BY samples. RSNA/CQ500 images public demo me nahi.

## 3. Website (static)
Vercel/Netlify par `website/` deploy; `VITE_MOCK=1` default; API available ho to `VITE_API_BASE`.

## 4. Backup plan
Poore flow ki screen recording (3-4 cases), screenshots, PDF sample. Live demo fail ho to wahi dikhao.

## 5. Release checklist
- [ ] `docker-compose up` clean machine par chalta hai
- [ ] Hosted link phone par khulta hai
- [ ] Website live URL
- [ ] README me run steps + links + licences + disclaimer
- [ ] GitHub repo me large data/weights nahi (git-ignored), model cards hain
