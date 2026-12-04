# 02 - Scope, Coverage aur Data

Source of truth: `shared/findings_registry.json`. Status update model metrics aane ke baad.

## A. Brain compartment-wise coverage
| Compartment | Findings | Modality |
|---|---|---|
| Skull | Fracture | CT |
| Meninges / extra-axial | Epidural, Subdural, Subarachnoid bleed; meningioma | CT, MRI |
| Brain tissue (parenchyma) | Intraparenchymal bleed, infarct, tumor (CT+MRI), perihematomal edema, MS lesions, dementia stage | CT + MRI |
| Ventricles / CSF | Intraventricular bleed, hydrocephalus | CT |
| Midline / pressure | Midline shift, mass effect | CT |
| Pituitary / sellar | Pituitary tumor class | MRI |
| Blood vessels | **Not covered** (aneurysm, CVT, AVM: CTA/MRA data verify nahi) | - |
| Lobe / brainstem-wise location | **Not covered** (sirf heatmap) | - |
Presentation me bolo: **"compartment-wise coverage"**.

## B. Final findings
**CT (12 core outputs):** ICH any + 5 subtypes (6), midline shift, mass effect (2), infarct, hydrocephalus, fracture (3), tumor (1). Extra: bleed segmentation + volume (synopsis), ASPECTS **estimate** (experimental), perihematomal edema (bonus).
**MRI (3 modules):** tumor (4 classes), dementia stage (demo-only), MS lesion (conditional).

## C. Datasets (verified; sizes sources ke hisaab se)
| Finding | Dataset | Size / labels | Access / licence | Risk |
|---|---|---|---|---|
| ICH + 5 subtypes | RSNA 2019 | 25,000+ exams, slice labels, no masks | Controlled; non-commercial; no redistribution | Green |
| ICH study-level, external test | CQ500 (headctstudy.qure.ai) | 491 scans; ICH 205; midline shift 65; mass effect 127; fracture 34 | Public; licence not stated; re-host mat karo | Green |
| ICH extra (Indian) | TBI-HemoCT (Mendeley) | ~60,000 PNG, subtype folders; epidural augmented | CC BY 4.0 | Green |
| Bleed boxes | BHX (PhysioNet) | 6,283 manual + 39,668 extrapolated boxes | CC BY-SA 4.0 | Green |
| Bleed masks | Hemorica | 372 exams, 2D+3D masks | link/licence **verify** | Amber |
| | PhysioNet CT-ICH | 82 scans (75 released), masks + per-slice fracture | Restricted (DUA) | Amber |
| | INSTANCE 2022 | 100 train + 30 val volumes | Register + signed doc | Amber |
| Infarct / hydrocephalus / fracture | NeuroVision-CT (Mendeley) | 5 classes, ~1,000 images per class, one hospital, 2D | CC BY 4.0 | Amber |
| Infarct masks | CPAISD (112 NCCT), APIS (96), ISLES'24 (149, 99 GB) | masks | CPAISD licence verify; APIS registration; ISLES CC BY-NC-SA | Amber |
| CT tumor | IEEE DataPort brain CT (4 classes, 4,200 imgs) | **Skipped (no data): not accessed** | CC BY 4.0; login (verify) | Red |
| Edema around bleed | PHE-SICH-CT-IDS (Figshare) | 120 scans, ~3,511 slices | non-commercial | Amber |
| MRI tumor | Mendeley Brain Tumor MRI v5 | 12,064 images, 4 classes, T1c | CC BY 4.0 | Amber |
| MRI tumor masks | BRISC 2025 | 6,000 images, 4,793 masks | repo par licence check | Amber |
| MRI dementia | Mendeley Alzheimer MRI Preprocessed | 6,400 images, 128x128, imbalanced, source unnamed | CC BY 4.0; **demo-only** | Red |
| MRI MS | MSLesSeg | 75 patients T1/T2/FLAIR NIfTI, lesion masks | data licence agreement | Amber |
| Segmentation masks | Seg-CQ500 (Zenodo 8063221) | 51 CQ500 CT scans with 3D masks; working split 33/6/12 | CC BY 4.0 | Amber |
| ASPECTS | koi region-labelled dataset verify nahi | - | **experimental** | Red |
| Vessels, abscess, atrophy | koi verified open CT data nahi | - | future scope | Red |

## D. Dataset golden rules
1. **Patient-wise split** (ek patient ke slices train+test dono me nahi).
2. Har multi-class model **ek dataset ke andar** train; test doosre par (scanner/dataset shortcut se bachao).
3. TBI-HemoCT me epidural augmented hai: **augmented files par evaluate mat karo**.
4. Segmentation ke liye RSNA me masks nahi; mask datasets ya BHX-box **pseudo-masks** (clearly "pseudo-labels") + chhote asli-mask test set par Dice.
5. RSNA/CQ500 repo ya hosted demo me daalna mat. Demo ke liye CC BY wale ya synthetic data.
6. Jo approval wale datasets (CT-ICH, INSTANCE, APIS, MSLesSeg) aaj hi request karo; nahi mile to unke bina aage badho.
7. TBI-HemoCT is retained as a candidate dataset but is not used in the current repository training/evaluation evidence.

## E. Demo data policy
- Hosted demo: synthetic cases (`backend/app/demo/synthetic.py`, "NOT real patient data" label) + CC BY dataset ke chhote samples (attribution ke saath).
- Live demo laptop par: CQ500 DICOM cases (local only).
- Google se uthaye images: sirf UI screenshot/demo; accuracy claim nahi. AI-generated scans: test data nahi.
