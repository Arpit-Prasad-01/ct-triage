# Datasets and scope

## Coverage

| Compartment | Findings | Modality |
|---|---|---|
| Skull | Fracture | CT |
| Meninges | Epidural, subdural, subarachnoid bleed; meningioma | CT, MRI |
| Brain tissue | Intraparenchymal bleed, infarct, tumor | CT, MRI |
| Ventricles | Intraventricular bleed, hydrocephalus | CT |
| Midline | Midline shift (heuristic) | CT |
| Pituitary | Pituitary tumor class | MRI |

Blood vessel disease and lobe-level location are not covered.

## Datasets used

| Dataset | Use | Licence |
|---|---|---|
| RSNA ICH 2019 | Hemorrhage training and internal test | Non-commercial, no redistribution |
| CQ500 (Kaggle mirror) | External test only, 471 scans | CC BY-NC-SA 4.0 as shown on the mirror |
| Seg-CQ500 (Zenodo 8063221) | Segmentation, 33/6/12 split | CC BY 4.0 |
| NeuroVision CT (Mendeley) | Multi-finding CT | CC BY 4.0 |
| Mendeley Brain Tumor MRI v5 | MRI tumor | CC BY 4.0 |

CT tumor, dementia, multiple sclerosis and edema have no trained model here. Details of sampling and splits are in [../ml/DATA_CARD.md](../ml/DATA_CARD.md).

## Rules
- Split by patient where patient IDs exist.
- Never commit or host RSNA or CQ500 data.
- Hosted demos use synthetic data only.
