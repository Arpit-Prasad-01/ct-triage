# P1 ka simple explanation

Ye repo research prototype hai. Iska output diagnosis nahi hai. NeuroVision module sirf screening/demo ke liye hai, aur segmentation ke real results abhi **PENDING** hain.

## Segmentation mein kya add hua

`ml/prepare_seg_data.py` supplied source cells ke basis par NIfTI CT aur ICH mask read karta hai. Yeh LAS orientation check karta hai, axial view banata hai, teen fixed CT windows use karta hai, 256x256 images banata hai, training mein source wala slice step rakhta hai, aur VAL/TEST ke liye native mask save karta hai. Split seed 42, volume ordering, window values, orientation conversion, resize mode, aur mask threshold source ke jaise hi rakhe gaye hain.

`ml/report_val_dice_per_scan.py` VAL-only report banata hai. Yeh TEST read nahi karta, threshold select nahi karta, aur checkpoint change nahi karta. Real Dice result **PENDING** hai kyunki repository mein real data/checkpoint nahi hai. Synthetic test real Seg-CQ500 test nahi hai.

## NeuroVision re-split

`ml/nv_resplit.py` source logic ke hisaab se 16x16 binary average-hash distance `<= 2` par groups banata hai. Repo report ke hisaab se train 5,000 files / 2,303 groups, val 750 / 331 groups, aur test 750 / 330 groups hain. 330 groups sirf TEST ke hain; no group crosses splits. Effective test n about 330 hai, 750 nahi. 750 test images mein nearest train match count distance `<=4` par 405, `<=6` par 560, aur `<=10` par 656 hai. Patient ID available nahi hai, isliye patient-level leakage ko rule out nahi kar sakte. Is wajah se model card mein sirf screening/demo wording rakhi gayi hai.

## Latency note

`models/latency_table.json` mein approximately 29 ms/30 slices **ct_multidisease** ke FP32 model-only entry se aata hai:

```json
"ct_multidisease": {
  "fp32": {
    "30_slices": {
      "slices": 30,
      "runs": 10,
      "median_ms": 28.9,
      "min_ms": 27.0,
      "max_ms": 33.2,
      "ms_per_slice": 0.96
    }
  }
}
```

Ismein poori pipeline include nahi hai. INT8 slower tha aur uski accuracy check nahi hui.

## ICH classifier, MRI model aur ONNX parity

ICH classifier ke internal metrics slice-level hain: `models/test_metrics.json` mein any-ICH AUC `0.9623`, sensitivity `0.9068`, aur specificity `0.8738` hai. CQ500 external report mein max aggregation par AUC `0.8819` hai, jo `0.90` target se neeche hai, aur specificity `0.1971` hai. Model card isliye low-specificity aur false-alarm limitation clearly rakhta hai.

MRI tumor model ke model card mein internal aur external metrics **MISSING** hain. Checked files: `models/mri_tumor.model_card.json`, `models/test_metrics.json`, `models/cq500_metrics.json`, `models/multidisease_test_metrics.json`, `models/latency_table.json`, aur `ml/train_mri_tumor.py`. Card ke mutabik 2,414 MRI test files mein se 276 training files ke byte-identical duplicates hain, isliye reported test performance optimistic ho sakti hai. Isse alag additional near-duplicate result **MISSING in repo** hai. MRI module screening/demo only hai.

ONNX parity ke liye model cards max absolute differences record karte hain: ICH classifier logits `4.29e-6` aur features `1.48e-5`; ct_multidisease logits `2.47e-6` aur features `1.17e-5`; MRI logits `1.91e-6` aur features `1.43e-5`. Real model files repository mein nahi hain, isliye target-machine parity rerun **MISSING** hai.

## Is change mein kya nahi kiya

`ml/train_ich_seg.py` ko touch nahi kiya. Findings registry aur progress checklist ko edit nahi kiya; unke liye sirf `docs/P1_PROPOSED_CHANGES.md` mein draft suggestions hain. Dementia, MS, aur PHE team confirmation pending hain. CT tumor ke liye training data missing hai.

## Source se difference

Do required path changes kiye gaye: notebook ke embedded paths ko CLI arguments banaya gaya, aur generated files user ke diye output paths mein jaate hain. Safety ke liye `--out` ko base ke equal, base ke andar, ya base ke ancestor hone par reject kiya gaya; existing non-empty output, base ke andar manifest, aur symlink output bhi reject hote hain. Source ka `rmtree` hata diya gaya. NeuroVision source cell ka optional matplotlib preview add nahi kiya gaya; grouping, assignment, manifest, symlink output, aur near-duplicate counts rakhe gaye hain. Windows symlink behavior **NOT TESTED** hai. Koi dataset, notebook, token, ya model artifact commit nahi kiya gaya.
