"""
train_ich_cls.py - ICH multi-label classifier (RSNA subset)  |  Team Tensor, P1 (ML)

What this does (simple):
  1. Reads rsna_subset_split.csv (image_id, 6 labels, patient_id, split).
  2. Opens each DICOM, converts pixels to HU, makes 3 windows (brain/subdural/bone)
     = 3 channels, resizes to IMG x IMG.
  3. Trains MobileNetV3 to predict 6 labels:
     [any, epidural, intraparenchymal, intraventricular, subarachnoid, subdural]
  4. After every epoch: val AUC per class, saves last + best checkpoint.

Run on Kaggle (GPU):
  smoke test (no data needed):  python train_ich_cls.py --smoke
  tiny real run:                python train_ich_cls.py --limit 2000 --epochs 1
  full run:                     python train_ich_cls.py --epochs 5 --max-minutes 540

Notes:
  - The TEST split is never used here. It stays untouched for the final evaluation.
  - Head is ONE Linear layer on pooled features, so classic CAM works later
    (contract section 11: ONNX gives logits + features, cam.npy = head weights).
  - The window function below should later be replaced by the shared
    preprocess function from backend/app/pipeline (same function for train + app).
"""
import argparse
import json
import os
import random
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

LABELS = ["any", "epidural", "intraparenchymal",
          "intraventricular", "subarachnoid", "subdural"]

# (window width, window level) in HU - values from the project plan
WINDOWS = {"brain": (80, 40), "subdural": (200, 80), "bone": (2800, 600)}

DEFAULT_BASE = ("/kaggle/input/competitions/rsna-intracranial-hemorrhage-detection/"
                "rsna-intracranial-hemorrhage-detection")
DEFAULT_CSV = "/kaggle/working/rsna_subset_split.csv"

IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)


# ----------------------------------------------------------------------------
# Preprocessing
# ----------------------------------------------------------------------------
def apply_window(hu, width, level):
    """HU array -> values in [0, 1] for the given window."""
    lo, hi = level - width / 2.0, level + width / 2.0
    return (np.clip(hu, lo, hi) - lo) / (hi - lo)


def dicom_to_3ch(path):
    """DICOM file -> float32 array (3, H, W): brain / subdural / bone windows."""
    import pydicom
    ds = pydicom.dcmread(path)
    slope = float(getattr(ds, "RescaleSlope", 1) or 1)
    intercept = float(getattr(ds, "RescaleIntercept", 0) or 0)
    hu = ds.pixel_array.astype(np.float32) * slope + intercept
    chans = [apply_window(hu, w, l) for (w, l) in WINDOWS.values()]
    return np.stack(chans, axis=0).astype(np.float32)


class RsnaDataset(Dataset):
    def __init__(self, df, base, img_size, train, use_pretrained_norm=True):
        self.ids = df["image_id"].tolist()
        self.y = df[LABELS].values.astype(np.float32)
        self.base = base
        self.img_size = img_size
        self.train = train
        self.norm = use_pretrained_norm
        self.n_failed = 0  # per-worker counter, only for debugging

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        path = os.path.join(self.base, "stage_2_train", self.ids[i] + ".dcm")
        try:
            x = torch.from_numpy(dicom_to_3ch(path))
        except Exception as e:  # bad/corrupt file: use a black image, but tell us
            self.n_failed += 1
            print(f"[warn] failed to read {self.ids[i]}: {e}")
            x = torch.zeros(3, self.img_size, self.img_size)
        x = F.interpolate(x.unsqueeze(0), size=(self.img_size, self.img_size),
                          mode="bilinear", align_corners=False,
                          antialias=True).squeeze(0)
        if self.train and random.random() < 0.5:  # light augmentation
            x = torch.flip(x, dims=[2])
        if self.norm:
            x = (x - IMAGENET_MEAN) / IMAGENET_STD
        return x, torch.from_numpy(self.y[i])


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------
class IchNet(nn.Module):
    """MobileNetV3 backbone + ONE linear head (needed for classic CAM)."""

    def __init__(self, arch="mobilenet_v3_small", pretrained=True):
        super().__init__()
        import torchvision.models as tvm
        weights = "DEFAULT" if pretrained else None
        try:
            m = getattr(tvm, arch)(weights=weights)
        except Exception as e:
            print(f"[warn] could not load pretrained weights ({e}); using random init")
            m = getattr(tvm, arch)(weights=None)
        self.features = m.features
        c = m.classifier[0].in_features  # channels of the last feature map
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.head = nn.Linear(c, len(LABELS))

    def forward(self, x, return_features=False):
        f = self.features(x)                 # (N, C, h, w)  <- used for CAM
        logits = self.head(self.pool(f).flatten(1))
        return (logits, f) if return_features else logits


# ----------------------------------------------------------------------------
# Train / eval helpers
# ----------------------------------------------------------------------------
def compute_pos_weight(df, cap):
    """neg/pos per class, capped, so rare classes (epidural) count more."""
    pos = df[LABELS].sum().values.astype(np.float64)
    neg = len(df) - pos
    pw = np.minimum(neg / np.maximum(pos, 1), cap)
    return torch.tensor(pw, dtype=torch.float32)


@torch.no_grad()
def evaluate(model, loader, device):
    from sklearn.metrics import roc_auc_score
    model.eval()
    ps, ys = [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
            p = torch.sigmoid(model(x))
        ps.append(p.float().cpu().numpy())
        ys.append(y.numpy())
    p, y = np.concatenate(ps), np.concatenate(ys)
    aucs = {}
    for k, name in enumerate(LABELS):
        if y[:, k].min() == y[:, k].max():  # only one class present -> AUC undefined
            aucs[name] = None
        else:
            aucs[name] = float(roc_auc_score(y[:, k], p[:, k]))
    vals = [v for v in aucs.values() if v is not None]
    aucs["mean"] = float(np.mean(vals)) if vals else None
    return aucs


def smoke_test(args, device):
    """Random tensors through model + loss + backward. No data needed."""
    print("== SMOKE TEST (random tensors) ==")
    model = IchNet(args.arch, pretrained=False).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    crit = nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")
    for step in range(3):
        x = torch.randn(4, 3, args.img_size, args.img_size, device=device)
        y = (torch.rand(4, len(LABELS), device=device) > 0.7).float()
        with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
            logits, feats = model(x, return_features=True)
            loss = crit(logits, y)
        opt.zero_grad()
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        print(f"step {step}: loss={loss.item():.4f} logits={tuple(logits.shape)} "
              f"features={tuple(feats.shape)}")
    assert logits.shape == (4, len(LABELS))
    print("SMOKE TEST OK")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE, help="RSNA competition folder")
    ap.add_argument("--csv", default=DEFAULT_CSV, help="rsna_subset_split.csv")
    ap.add_argument("--out", default="/kaggle/working/ich_cls", help="output folder")
    ap.add_argument("--arch", default="mobilenet_v3_small",
                    choices=["mobilenet_v3_small", "mobilenet_v3_large"])
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pos-weight-cap", type=float, default=10.0)
    ap.add_argument("--max-minutes", type=float, default=0,
                    help="stop after this many minutes (0 = no limit)")
    ap.add_argument("--limit", type=int, default=0,
                    help="use only N train + N/5 val images (quick test)")
    ap.add_argument("--no-pretrained", action="store_true")
    ap.add_argument("--resume", default="", help="path to last.pt to continue")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--smoke", action="store_true", help="random-tensor test only")
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device)

    if args.smoke:
        smoke_test(args, device)
        return

    os.makedirs(args.out, exist_ok=True)
    df = pd.read_csv(args.csv)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    val_df = df[df["split"] == "val"].reset_index(drop=True)
    if args.limit:
        train_df = train_df.sample(min(args.limit, len(train_df)), random_state=args.seed)
        val_df = val_df.sample(min(max(args.limit // 5, 100), len(val_df)),
                               random_state=args.seed)
    print(f"train={len(train_df)}  val={len(val_df)}  (test split is NOT used)")

    pretrained = not args.no_pretrained
    tr = RsnaDataset(train_df, args.base, args.img_size, train=True)
    va = RsnaDataset(val_df, args.base, args.img_size, train=False)
    tl = DataLoader(tr, batch_size=args.batch, shuffle=True, num_workers=args.workers,
                    pin_memory=device.type == "cuda", drop_last=True)
    vl = DataLoader(va, batch_size=args.batch, shuffle=False, num_workers=args.workers,
                    pin_memory=device.type == "cuda")

    model = IchNet(args.arch, pretrained=pretrained).to(device)
    pw = compute_pos_weight(train_df, args.pos_weight_cap).to(device)
    print("pos_weight:", dict(zip(LABELS, [round(float(v), 2) for v in pw])))
    crit = nn.BCEWithLogitsLoss(pos_weight=pw)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")

    start_epoch, best, history = 0, -1.0, []
    if args.resume and os.path.exists(args.resume):
        ck = torch.load(args.resume, map_location=device)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        sched.load_state_dict(ck["sched"])
        start_epoch, best, history = ck["epoch"] + 1, ck["best"], ck["history"]
        print(f"resumed from {args.resume} at epoch {start_epoch}")

    t0 = time.time()
    for epoch in range(start_epoch, args.epochs):
        model.train()
        run_loss, n = 0.0, 0
        for i, (x, y) in enumerate(tl):
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
                loss = crit(model(x), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            run_loss += loss.item()
            n += 1
            if i % 100 == 0:
                print(f"epoch {epoch+1} step {i}/{len(tl)} loss {run_loss/n:.4f} "
                      f"({(time.time()-t0)/60:.1f} min)")
            if args.max_minutes and (time.time() - t0) / 60 > args.max_minutes:
                break
        sched.step()

        aucs = evaluate(model, vl, device)
        rec = {"epoch": epoch + 1, "train_loss": run_loss / max(n, 1), "val_auc": aucs}
        history.append(rec)
        print(f"== epoch {epoch+1} val AUC:", json.dumps(aucs, indent=1))

        state = {"model": model.state_dict(), "opt": opt.state_dict(),
                 "sched": sched.state_dict(), "epoch": epoch,
                 "best": best, "history": history,
                 "labels": LABELS, "arch": args.arch, "img_size": args.img_size}
        score = aucs["mean"] if aucs["mean"] is not None else -1.0
        if score > best:
            best = score
            state["best"] = best
            torch.save({"model": model.state_dict(), "labels": LABELS,
                        "arch": args.arch, "img_size": args.img_size,
                        "val_auc": aucs, "epoch": epoch + 1},
                       os.path.join(args.out, "best.pt"))
            print(f"saved best.pt (mean val AUC {best:.4f})")
        torch.save(state, os.path.join(args.out, "last.pt"))
        with open(os.path.join(args.out, "history.json"), "w") as f:
            json.dump(history, f, indent=1)

        if args.max_minutes and (time.time() - t0) / 60 > args.max_minutes:
            print("time budget reached, stopping")
            break

    print("done. best mean val AUC:", best)


if __name__ == "__main__":
    main()
