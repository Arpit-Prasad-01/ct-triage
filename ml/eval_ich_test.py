"""
eval_ich_test.py - Evaluate best.pt on the TEST split (slice-level).  Team Tensor, P1

What it does:
  1. Predicts probabilities on val and test.
  2. Picks one threshold per class on VAL only (Youden J). Test is never used to pick it.
  3. On TEST reports: AUC, sensitivity, specificity, TP/FN/TN/FP, 95% bootstrap CI.
  4. Saves test_metrics.json and test_predictions.csv.
Runs on Kaggle (needs RSNA data + train_ich_cls.py in the same folder).
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, roc_curve
from torch.utils.data import DataLoader

from train_ich_cls import DEFAULT_BASE, DEFAULT_CSV, LABELS, IchNet, RsnaDataset


@torch.no_grad()
def predict(model, df, args, device):
    ds = RsnaDataset(df, args.base, args.img_size, train=False)
    dl = DataLoader(ds, batch_size=args.batch, shuffle=False,
                    num_workers=args.workers, pin_memory=device.type == "cuda")
    model.eval()
    ps = []
    for i, (x, _) in enumerate(dl):
        x = x.to(device, non_blocking=True)
        with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
            ps.append(torch.sigmoid(model(x)).float().cpu().numpy())
        if i % 20 == 0:
            print(f"  batch {i}/{len(dl)}")
    return np.concatenate(ps), df[LABELS].values.astype(int)


def youden_threshold(y, p):
    fpr, tpr, thr = roc_curve(y, p)
    return float(thr[np.argmax(tpr - fpr)])


def counts(y, p, t):
    pred = p >= t
    tp = int((pred & (y == 1)).sum())
    fn = int((~pred & (y == 1)).sum())
    tn = int((~pred & (y == 0)).sum())
    fp = int((pred & (y == 0)).sum())
    return tp, fn, tn, fp


def bootstrap_ci(y, p, t, n_boot, seed):
    rng = np.random.default_rng(seed)
    aucs, sens, spec = [], [], []
    N = len(y)
    for _ in range(n_boot):
        i = rng.integers(0, N, N)
        yy, pp = y[i], p[i]
        if yy.min() == yy.max():
            continue
        aucs.append(roc_auc_score(yy, pp))
        pred = pp >= t
        sens.append((pred & (yy == 1)).sum() / (yy == 1).sum())
        spec.append((~pred & (yy == 0)).sum() / (yy == 0).sum())
    ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    return ci(aucs), ci(sens), ci(spec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--csv", default=DEFAULT_CSV)
    ap.add_argument("--ckpt", default="/kaggle/working/ich_cls/best.pt")
    ap.add_argument("--out", default="/kaggle/working/ich_cls")
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=0, help="quick test: N rows per split")
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ck = torch.load(args.ckpt, map_location=device)
    args.img_size = ck["img_size"]
    model = IchNet(ck["arch"], pretrained=False).to(device)
    model.load_state_dict(ck["model"])
    print(f"loaded {args.ckpt} (epoch {ck.get('epoch')}, arch {ck['arch']}, img {args.img_size})")

    df = pd.read_csv(args.csv)
    val_df = df[df["split"] == "val"].reset_index(drop=True)
    test_df = df[df["split"] == "test"].reset_index(drop=True)
    if args.limit:
        val_df, test_df = val_df.head(args.limit), test_df.head(args.limit)
    print(f"val={len(val_df)}  test={len(test_df)}")

    print("predicting val (only to choose thresholds) ...")
    pv, yv = predict(model, val_df, args, device)
    print("predicting test ...")
    pt, yt = predict(model, test_df, args, device)

    os.makedirs(args.out, exist_ok=True)
    pred_df = test_df[["image_id"]].copy()
    for k, name in enumerate(LABELS):
        pred_df["p_" + name] = pt[:, k]
    pred_df.to_csv(os.path.join(args.out, "test_predictions.csv"), index=False)

    res = {"checkpoint": args.ckpt, "level": "slice", "n_test": int(len(test_df)),
           "threshold_rule": "Youden J chosen on val split", "n_boot": args.boot,
           "classes": {}}
    print(f"\n{'class':<18}{'pos':>6} {'AUC [95% CI]':<26}{'sens [CI]':<24}{'spec [CI]':<24}")
    for k, name in enumerate(LABELS):
        y, p = yt[:, k], pt[:, k]
        if y.min() == y.max() or yv[:, k].min() == yv[:, k].max():
            res["classes"][name] = {"note": "only one class present, metrics undefined"}
            print(f"{name:<18} skipped (one class only)")
            continue
        t = youden_threshold(yv[:, k], pv[:, k])
        tp, fn, tn, fp = counts(y, p, t)
        auc = float(roc_auc_score(y, p))
        auc_ci, sens_ci, spec_ci = bootstrap_ci(y, p, t, args.boot, args.seed + k)
        sens, spec = tp / (tp + fn), tn / (tn + fp)
        res["classes"][name] = {
            "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()),
            "auc": auc, "auc_ci95": auc_ci,
            "threshold": t, "sensitivity": sens, "sens_ci95": sens_ci,
            "specificity": spec, "spec_ci95": spec_ci,
            "tp": tp, "fn": fn, "tn": tn, "fp": fp}
        print(f"{name:<18}{int(y.sum()):>6} "
              f"{auc:.3f} [{auc_ci[0]:.3f},{auc_ci[1]:.3f}]    "
              f"{sens:.3f} [{sens_ci[0]:.2f},{sens_ci[1]:.2f}]    "
              f"{spec:.3f} [{spec_ci[0]:.2f},{spec_ci[1]:.2f}]")

    with open(os.path.join(args.out, "test_metrics.json"), "w") as f:
        json.dump(res, f, indent=1)
    print("\nsaved test_metrics.json + test_predictions.csv in", args.out)


if __name__ == "__main__":
    main()