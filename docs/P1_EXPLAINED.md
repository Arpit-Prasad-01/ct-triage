# P1 ka simple explanation

Ye repo research prototype hai. Iska output diagnosis nahi hai. Segmentation **EXPERIMENTAL / DEMO ONLY** hai. Chhota ya khali mask bleed ko rule out karne ya urgency kam karne ke liye use nahi hoga.

## Segmentation: repo code aur owner-reported run

Repo mein `ml/prepare_seg_data.py`, `ml/eval_ich_seg.py`, aur `ml/export_ich_seg_onnx.py` code maujood hai. Preparation source-cell path se CT windows, 256x256 antialias bilinear resize, 8-bit rounding, masks aur split NPZ banane ke liye hai. Actual segmentation dataset is **Seg-CQ500 / Zenodo 8063221**; real data par in scripts ka execution is repository mein **NOT TESTED** hai. `ml/train_ich_seg.py` ko is patch mein touch nahi kiya; training fix commit `852cb3d` is branch mein hai.

Owner-reported local run (repo mein independently verified nahi): split 33/6/12 scans, 40 epochs; threshold `0.80` VAL par choose hua, `0.2–0.8` grid ka upper edge. VAL mean Dice `0.682`. TEST n=12 mean Dice `0.493`, mean volume error `51.71 cm3`. CT-108 ko hata kar secondary n=11 Dice `0.538`, error `11.78 cm3`. CT-108 lagbhag poora miss hua: predicted `2.5` vs actual `493.4 cm3`; wajah **unknown**.

Owner ke mutabik ONNX input 256x256 hai aur random-input parity batch 1, 2, 5, 30 pass hui. Parity result model card mein recorded hai; ONNX file git mein nahi hai. Segmentation latency measure nahi hui.

Training fix commit `852cb3d` aur segmentation card commit `ec9b3d3` is branch mein hain. Card: `models/ct_ich_seg.model_card.json`. Model/data files commit nahi kiye gaye.

## ICH classifier, MRI aur ONNX parity

ICH classifier ke repo evidence mein `models/test_metrics.json` ka any-ICH AUC `0.9623`, sensitivity `0.9068`, specificity `0.8738` hai. CQ500 external max aggregation AUC `0.8819` hai, `0.90` target se neeche, aur specificity `0.1971` hai. ICH classifier thresholds is task mein change nahi kiye gaye.

`models/cq500_metrics.json` ke repo evidence ke mutabik CQ500 par 471 scans, study-level `max` aggregation, aur RSNA validation thresholds use hue. Ye Kaggle evaluation preprocessing ke results hain; current pipeline ka resize alag hai. Format: **AUC / sensitivity / specificity**.

| ICH class | AUC / sensitivity / specificity |
|---|---:|
| Any | `0.882 / 0.990 / 0.197` |
| Epidural | `0.810 / 1.000 / 0.237` (12 positive) |
| Intraparenchymal | `0.878 / 0.915 / 0.456` |
| Intraventricular | `0.982 / 1.000 / 0.465` |
| Subarachnoid | `0.913 / 0.965 / 0.312` |
| Subdural | `0.875 / 0.959 / 0.258` |

Registry badge: ICH classifier findings `screening`; `ct_ich_seg` `demo-only`. TBI-HemoCT evaluation result is **MISSING** in this repo.

MRI overlap (owner's saved test run): of 2414 test images, 1874 (77.6%) had a near-duplicate in Train (16x16 average hash, distance <= 10 of 256; loose threshold) and 1457 (60.4%) had an exact hash match (not the same as byte-identical; 276 files are byte-identical). Test accuracy 0.955 and macro AUC 0.996 are not evidence of performance on new data. Screening/demo only.

Repo model cards mein recorded classifier parity values hain: ICH logits `4.29e-6`, features `1.48e-5`; ct_multidisease logits `2.47e-6`, features `1.17e-5`; MRI logits `1.91e-6`, features `1.43e-5`. Yeh real model files yahan available nahi, isliye target-machine rerun **MISSING** hai. Segmentation parity ke owner-reported batch results alag hain aur upar diye gaye hain.

## NeuroVision aur latency

`ml/nv_resplit.py` aHash distance `<=2` grouping logic use karta hai. Repo data-card counts Train 5,000 files / 2,303 groups, VAL 750 / 331 groups, TEST 750 / 330 groups report karte hain. 330 groups sirf TEST ke hain; no group crosses splits aur effective test n about 330 hai. 750 test images mein train match: 405 (distance <=4), 560 (<=6), 656 (<=10); patient ID nahi hai, isliye patient-level leakage rule out nahi kar sakte. Model screening/demo only hai.

`models/latency_table.json` ka ~29 ms/30 slices entry `ct_multidisease` FP32 model-only hai, poori pipeline nahi. Segmentation ke liye available P2 note first 30 slices par roughly 1591 ms CPU time report karta hai; full-series benchmark nahi hai aur 500 ms target miss hota hai. Model cards mein `int8: false` hai: reported metrics FP32 hain; INT8 timing random calibration se bani thi aur INT8 accuracy checked nahi hui.

## Scope aur limitations

`ml/train_ich_seg.py`, `shared/`, aur `docs/API_CONTRACT.md` ko is task mein change nahi kiya. CT tumor **skipped (no data)** hai; data/model **MISSING** hai. Dementia **demo-only** hai; MS aur PHE **skipped** hain. `prepare_seg_data.py` aur `nv_resplit.py` real data par **NOT TESTED** hain.
