# P1 Data Card

Research prototype, decision support only. Numbers are measured by us unless marked.
Raw data is NOT in this repo (data/ is git-ignored). RSNA and CQ500 must never be re-hosted.

## 1. RSNA Intracranial Hemorrhage Detection (training + internal test)
- Source: Kaggle competition, stage_2_train DICOM + labels.
- Licence: non-commercial, no redistribution (per project docs/DATASETS_AND_SCOPE.md).
- Used: subset of 52,304 slices from 14,984 patients, sampled by us (not natural prevalence).
- Split: patient-wise, seed 42. Train 41,757 / val 5,262 / test 5,285. Patient overlap = 0.
- Epidural positives: train 2,480 / val 380 / test 285.
- Test set: about 62% slices are any-hemorrhage positive, so PPV on it is not realistic.
- Limits: slice-level labels, bootstrap CI is slice-level (optimistic, not patient-level).

## 2. CQ500 (external test only, never trained on)
- Source: Chilamkurthy et al., Lancet 2018 (arXiv:1803.05854). Original site was unreachable,
  used the Kaggle mirror crawford/qureai-headct (40.89 GB).
- Licence: CC BY-NC-SA 4.0 as shown on the Kaggle page. Do not re-host.
- Used: 471 scans. The mirror has 473 of the original 491; 2 had no usable series.
- One series per scan: no contrast in name, not bone kernel, thickness near 5 mm preferred.
- Labels: majority vote of 3 radiologists (2 of 3).
- Positives (471 scans): ICH 197, IPH 129, IVH 26, SDH 49, EDH 12, SAH 57,
  calvarial fracture 33, mass effect 122, midline shift 63.
- Limits: kernels SB and SA not understood; EDH has only 12 positives (very wide CI);
  some scans are JPEG Lossless (needs pylibjpeg).

## 3. NeuroVision-CT (infarct / hydrocephalus / fracture)
- Source: Mendeley Data mcgz47rsg2 v2. Licence: CC BY 4.0 per project docs (to confirm on the page).
- Size: 6,500 JPG, 512x512, 5 classes (Hydrocephalus, Intracerebral Hemorrhage,
  Ischemic Stroke, Normal, Traumatic Skull Fracture). Authors' split 1000/150/150 per class.
- Problem found: authors' Validation and Test are identical (750 files, 352 unique hashes).
- Fix: our own re-split on near-duplicate groups (aHash distance <= 2).
  Train has 5,000 files / 2,303 groups, val has 750 / 331 groups, and test has
  750 / 330 groups. The 330-group figure is for TEST only. No group crosses splits.
  Among 750 test images, a train match was found for 405 images at distance <= 4,
  560 at distance <= 6, and 656 at distance <= 10.
- Limits: no patient ID is available, so patient-level leakage cannot be ruled out;
  a hash group is not a patient. Effective test n is about 330, not 750.
  The data is single-source 2D JPG with no HU. Screening/demo only.

## 4. Brain Tumor MRI Dataset V5 (Mendeley, Hira et al. 2025)
- DOI: 10.17632/zwr4ntf94j.5. Licence: CC BY 4.0 (confirmed on the page). Newer versions exist (v9).
- MRI overlap (owner's saved test run): of 2414 test images, 1874 (77.6%) had a near-duplicate in Train (16x16 average hash, distance <= 10 of 256; loose threshold) and 1457 (60.4%) had an exact hash match (not the same as byte-identical; 276 files are byte-identical). Test accuracy 0.955 and macro AUC 0.996 are not evidence of performance on new data. Screening/demo only.
- Size: 12,064 JPG, 512x512, T1 contrast-enhanced, 4 classes (glioma, meningioma, notumor, pituitary).
- Authors' split: train 9,650 / test 2,414.
- Problem found: 12,064 files have only 10,892 unique hashes; 276 of the 2,414 test files
  are byte-identical to train files.
- So test metrics are optimistic. No patient ID. Screening/demo only. Not re-split yet.

## 5. Seg-CQ500 (segmentation labels)
- Public record: [Zenodo 8063221](https://zenodo.org/records/8063221), DOI `10.5281/zenodo.8063221`.
- Dataset: 3D intracranial-haemorrhage masks for 51 CT scans from CQ500, labelled by two trained radiologists.
- Licence: **Creative Commons Attribution 4.0 International (CC BY 4.0)**. This is verified in the Zenodo API metadata (`license.id = cc-by-4.0`) and the NIAID catalogue entry.
- Citation requested by the record: Spahr A, Ståhle J, Wang C, Kaijser M (2023), *Label-efficient deep semantic segmentation of intracranial hemorrhages in CT-scans*, Frontiers in Neuroimaging 2:1157565, DOI `10.3389/fnimg.2023.1157565`.
- Private working layout used by the segmentation scripts: 33 train / 6 val / 12 test scans, with per-scan NPZ files and `seg_split.json`. The real files are not in this repository.
- Volume caveat: the axis order of `zooms` is not verified. Code uses only `product(zooms) / 1000`; verified CT-108 values `[0.496, 0.496, 0.684]` give 493.4 cm3 by that product. Do not label the three values as `(dz, dy, dx)`.
- Metrics: real training/test metrics are pending. No segmentation metric is claimed here.

## 6. Not used / not accessed
- IEEE DataPort Brain CT (DOI 10.21227/n9jf-tp19): subscription required, not accessed.
  ct_tumor has no training data.
- TBI-HemoCT, BRISC, BHX, other mask datasets: not downloaded.
