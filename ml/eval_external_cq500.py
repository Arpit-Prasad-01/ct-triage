"""
eval_external_cq500.py - External test of best.pt on CQ500 (study-level).  Team Tensor, P1

Slice probabilities -> study probability (max, and top-k mean) -> AUC, sens, spec + 95% bootstrap CI.
Thresholds come from RSNA val (test_metrics.json), NOT tuned on CQ500.
Primary aggregation = max (fixed in advance). topk_mean is secondary.
Needs on Kaggle: cq500_study_index.csv, train_ich_cls.py, and
  pip install pylibjpeg pylibjpeg-libjpeg   (some CQ500 scans are JPEG Lossless)
"""
import argparse, json, os, sys, time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score
from torch.utils.data import DataLoader, Dataset

sys.path.insert(0, "/kaggle/working")
from train_ich_cls import IchNet, dicom_to_3ch, IMAGENET_MEAN, IMAGENET_STD

MODEL_LABELS = ["any", "epidural", "intraparenchymal", "intraventricular", "subarachnoid", "subdural"]
CQ_COLS = ["ICH", "EDH", "IPH", "IVH", "SAH", "SDH"]   # same order as MODEL_LABELS
THR = {"any": 0.39404296875, "epidural": 0.055511474609375,
       "intraparenchymal": 0.402587890625, "intraventricular": 0.50537109375,
       "subarachnoid": 0.448486328125, "subdural": 0.51220703125}


class SliceDS(Dataset):
    def __init__(self, items, img):
        self.items, self.img = items, img

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        si, path = self.items[i]
        ok = 1
        try:
            x = torch.from_numpy(dicom_to_3ch(path))
        except Exception:
            x, ok = torch.zeros(3, self.img, self.img), 0
        x = F.interpolate(x.unsqueeze(0), size=(self.img, self.img), mode="bilinear",
                          align_corners=False, antialias=True).squeeze(0)
        x = (x - IMAGENET_MEAN) / IMAGENET_STD
        return x, si, ok


def boot_ci(y, p, thr, n_boot, seed):
    rng = np.random.default_rng(seed)
    N, a, se, sp = len(y), [], [], []
    for _ in range(n_boot):
        i = rng.integers(0, N, N)
        yy, pp = y[i], p[i]
        if yy.min() == yy.max():
            continue
        a.append(roc_auc_score(yy, pp))
        pr = pp >= thr
        se.append((pr & (yy == 1)).sum() / (yy == 1).sum())
        sp.append((~pr & (yy == 0)).sum() / (yy == 0).sum())
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    return ci(a), ci(se), ci(sp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="/kaggle/working/cq500_study_index.csv")
    ap.add_argument("--ckpt", default="/kaggle/input/datasets/prasadarpit/ich-model/best.pt")
    ap.add_argument("--out", default="/kaggle/working/cq500_out")
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--topk", type=int, default=3)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--limit-scans", type=int, default=0, help="quick test on N random scans")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ck = torch.load(args.ckpt, map_location=device)
    img = ck["img_size"]
    model = IchNet(ck["arch"], pretrained=False).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    print(f"device={device} ckpt epoch={ck.get('epoch')} arch={ck['arch']} img={img}")

    df = pd.read_csv(args.index)
    if args.limit_scans:
        df = df.sample(min(args.limit_scans, len(df)), random_state=args.seed)
    df = df.reset_index(drop=True)

    items = []
    for si, d in enumerate(df["series_dir"]):
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(".dcm"):
                items.append((si, os.path.join(d, f)))
    print(f"scans={len(df)}  slices={len(items)}")

    dl = DataLoader(SliceDS(items, img), batch_size=args.batch, shuffle=False,
                    num_workers=args.workers)
    P, S, OK = [], [], []
    t0 = time.time()
    with torch.no_grad():
        for b, (x, si, ok) in enumerate(dl):
            P.append(torch.sigmoid(model(x.to(device))).cpu().numpy())
            S.append(si.numpy()); OK.append(ok.numpy())
            if b % 20 == 0:
                print(f"  batch {b}/{len(dl)}  ({(time.time()-t0)/60:.1f} min)")
    P, S, OK = np.concatenate(P), np.concatenate(S), np.concatenate(OK).astype(bool)
    print(f"slices failed to read: {int((~OK).sum())} of {len(OK)}")
    P, S = P[OK], S[OK]

    n = len(df)
    agg = {"max": np.full((n, 6), np.nan), "topk_mean": np.full((n, 6), np.nan)}
    for s in range(n):
        rows = P[S == s]
        if len(rows) == 0:
            continue
        agg["max"][s] = rows.max(axis=0)
        k = min(args.topk, len(rows))
        agg["topk_mean"][s] = np.sort(rows, axis=0)[-k:].mean(axis=0)
    keep = ~np.isnan(agg["max"][:, 0])
    print(f"scans with predictions: {int(keep.sum())} of {n}")

    os.makedirs(args.out, exist_ok=True)
    res = {"dataset": "CQ500 (mirror: kaggle crawford/qureai-headct)", "n_scans": int(keep.sum()),
           "label_rule": "majority vote of 3 radiologists (>=2)", "threshold_source": "RSNA val (Youden J)",
           "primary_aggregation": "max", "topk": args.topk, "n_boot": args.boot, "results": {}}
    out_df = df.loc[keep, ["name"]].copy()

    for rule in ["max", "topk_mean"]:
        res["results"][rule] = {}
        print(f"\n== aggregation: {rule} ==")
        print(f"{'class':<18}{'pos':>5} {'AUC [95% CI]':<24}{'sens [CI]':<22}{'spec [CI]':<22}")
        for k, name in enumerate(MODEL_LABELS):
            y = np.array([((df.loc[i, f'R1:{CQ_COLS[k]}'] + df.loc[i, f'R2:{CQ_COLS[k]}']
                            + df.loc[i, f'R3:{CQ_COLS[k]}']) >= 2) for i in range(n)]).astype(int)[keep]
            p = agg[rule][keep, k]
            out_df[f"{rule}_{name}"] = p
            out_df[f"y_{name}"] = y
            if y.min() == y.max():
                print(f"{name:<18} skipped (one class only)")
                continue
            t = THR[name]
            pr = p >= t
            tp, fn = int((pr & (y == 1)).sum()), int((~pr & (y == 1)).sum())
            tn, fp = int((~pr & (y == 0)).sum()), int((pr & (y == 0)).sum())
            auc = float(roc_auc_score(y, p))
            a_ci, s_ci, p_ci = boot_ci(y, p, t, args.boot, args.seed + k)
            sens, spec = tp / (tp + fn), tn / (tn + fp)
            res["results"][rule][name] = {"n_pos": int(y.sum()), "n_neg": int((1 - y).sum()),
                "auc": auc, "auc_ci95": a_ci, "threshold": t,
                "sensitivity": sens, "sens_ci95": s_ci, "specificity": spec, "spec_ci95": p_ci,
                "tp": tp, "fn": fn, "tn": tn, "fp": fp}
            print(f"{name:<18}{int(y.sum()):>5} {auc:.3f} [{a_ci[0]:.3f},{a_ci[1]:.3f}]   "
                  f"{sens:.3f} [{s_ci[0]:.2f},{s_ci[1]:.2f}]   {spec:.3f} [{p_ci[0]:.2f},{p_ci[1]:.2f}]")

    with open(os.path.join(args.out, "cq500_metrics.json"), "w") as f:
        json.dump(res, f, indent=1)
    out_df.to_csv(os.path.join(args.out, "cq500_study_predictions.csv"), index=False)
    print("\nsaved cq500_metrics.json + cq500_study_predictions.csv in", args.out)


if __name__ == "__main__":
    main()