# 05 - Website structure (brain-structure based)

Core idea: website ka structure **brain anatomy** par based hai. User brain ke hisse (compartment) par click kare aur dekhe ki us hisse ke liye CT/MRI se kya cover hai, kis data par, kis status ke saath.

## Pages
| Page | Kya hai |
|---|---|
| Home | Hero (problem ek line me, Hindi line bhi), pipeline overview, coverage counters (registry se), disclaimer |
| Brain Explorer | Inline SVG brain diagram; clickable compartments: skull, meninges/extra-axial, brain tissue, ventricles, midline, pituitary/sellar, vessels; CT/MRI toggle; compartment ka colour = coverage status; click -> side panel: findings, status badges, datasets, honest notes; "not covered yet" clearly marked |
| Analyze | Upload (DICOM/zip/PNG) ya demo case; urgency banner; finding cards; metrics (volume, slice range, subtype probs, midline flag, ASPECTS "estimate"); EN/HI note toggle; WhatsApp text copy; PDF link; disclaimer |
| Findings Catalog | Searchable/filterable table (modality, compartment, status) |
| How it works | Architecture diagram, offline/privacy, explainability |
| Team | Names, roles, mentor, roll numbers (placeholders) |
| Resources | GitHub, docs, model cards, dataset credits/licences |

## Data flow
`shared/findings_registry.json` -> copy `website/src/data/` (npm predev/prebuild script) -> Explorer + Catalog. Analyze: `VITE_API_BASE` (real API) ya `VITE_MOCK=1` (fixtures `shared/mock/*.json`) - mock default taaki static hosting par bhi chale.

## Components
`BrainDiagram` (SVG + hit areas), `CompartmentPanel`, `FindingCard`, `StatusBadge`, `UrgencyBanner`, `MetricsGrid`, `NoteTabs (EN/HI/WhatsApp)`, `UploadDropzone`, `CoverageCounters`, `Disclaimer`.

## Design rules
- Clean clinical look, light+dark, mobile friendly, accessible contrast, keyboard-navigable diagram.
- Status badge colours: validated (green), screening (amber), demo-only (grey), experimental (purple), not covered (outlined).
- Honest copy: "decision support", "research prototype"; kabhi "better than radiologist" / "clinically validated" nahi.
- Hindi (Devanagari) for disclaimer, notes, hero line; EN/HI toggle nav + hero.

## Tech
React + Vite + TypeScript + Tailwind v3 + react-router (framer-motion optional). `vercel.json` SPA rewrite. `.env.example`: `VITE_API_BASE`, `VITE_MOCK=1`.

## Test checklist
Build pass; Home/Explorer/Analyze screenshots desktop + phone; Explorer me har compartment khulta hai; mock result sahi render; Hindi sahi dikhta hai; Lighthouse/accessibility quick check.
