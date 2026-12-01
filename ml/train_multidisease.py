"""
train_multidisease.py - NeuroVision-CT 5-class classifier  |  Team Tensor, P1 (ML)

What this does (simple):
  1. Reads the NeuroVision-CT folders (Training Set / Validation Set / Test Set),
     one sub-folder per class. Authors' split is used (no patient ID in this dataset).
  2. Opens each JPG as grayscale, copies it to 3 channels (JPG has no HU, so the
     3-window trick from the ICH model is NOT possible here), resizes to IMG x IMG.
  3. Trains MobileNetV3 with softmax (exactly ONE class per image) on 5 classes:
     [hemorrhage, ischemic_stroke, hydrocephalus, skull_fracture, normal]
  4. After every epoch: val accuracy + macro F1, saves last + best checkpoint.
  5. --eval-test (run ONCE at the end): test accuracy, per-class sensitivity /
     specificity, one-vs-rest AUC, confusion matrix, 95% bootstrap CI -> json.

Run on Kaggle (GPU if available):
  smoke test (no data needed):  python train_multidisease.py --smoke
  tiny real run:                python train_multidisease.py --limit 500 --epochs 1
  full run:                     python train_multidisease.py --epochs 8 --max-minutes 120
  final test (after training):  python train_multidisease.py --eval-test --ckpt /kaggle/working/multidisease/best.pt

Notes:
  - The TEST split is never used during training. It is read only with --eval-test.
  - Head is ONE Linear layer on pooled features, so classic CAM works later
    (contract section 11: ONNX gives logits + features, cam.npy = head weights).
  - Single-source, 2D JPG dataset, authors' split: report it as screening-level.
    Image-level bootstrap CI is optimistic (several slices may come from one patient).
  - Class order below is the contract order. It is saved inside best.pt too.
"""
import argparse
import json
import os
import random
import tempfile
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

# Contract order (model output index -> class name)
CLASSES = ["hemorrhage", "ischemic_stroke", "hydrocephalus", "skull_fracture", "normal"]

# Dataset folder name -> our class name
FOLDER_TO_CLASS = {
    "Intracerebral Hemorrhage": "hemorrhage",
    "Ischemic Stroke": "ischemic_stroke",
    "Hydrocephalus": "hydrocephalus",
    "Traumatic Skull Fracture": "skull_fracture",
    "Normal": "normal",
}

SPLIT_DIRS = {"train": "Training Set", "val": "Validation Set", "test": "Test Set"}

DEFAULT_BASE = ("/kaggle/input/datasets/prasadarpit/neurovision-ct/"
                "NeuroVision-CT Dataset V-1.0")

IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
IMG_EXT = (".jpg", ".jpeg", ".png")


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def list_split(base, split):
    """Return list of (file_path, class_index) for one split."""
    root = os.path.join(base, SPLIT_DIRS[split])
    items = []
    for folder, cname in FOLDER_TO_CLASS.items():
        d = os.path.join(root, folder)
        if not os.path.isdir(d):
            raise FileNotFoundError(f"missing folder: {d}")
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith(IMG_EXT):
                items.append((os.path.join(d, fn), CLASSES.index(cname)))
    return items


class NvDataset(Dataset):
    def __init__(self, items, img_size, train):
        self.items = items
        self.img_size = img_size
        self.train = train
        self.n_failed = 0  # per-worker counter, only for debugging

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        from PIL import Image
        path, y = self.items[i]
        try:
            im = Image.open(path).convert("L")
            a = np.asarray(im, dtype=np.float32) / 255.0
            x = torch.from_numpy(a).unsqueeze(0).repeat(3, 1, 1)  # 1 ch -> 3 ch
        except Exception as e:  # bad/corrupt file: use a black image, but tell us
            self.n_failed += 1
            print(f"[warn] failed to read {path}: {e}")
            x = torch.zeros(3, self.img_size, self.img_size)
        x = F.interpolate(x.unsqueeze(0), size=(self.img_size, self.img_size),
                          mode="bilinear", align_corners=False,
                          antialias=True).squeeze(0)
        if self.train and random.random() < 0.5:  # light augmentation
            x = torch.flip(x, dims=[2])
        x = (x - IMAGENET_MEAN) / IMAGENET_STD
        return x, y


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------
class MultiNet(nn.Module):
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
        self.head = nn.Linear(c, len(CLASSES))

    def forward(self, x, return_features=False):
        f = self.features(x)                 # (N, C, h, w)  <- used for CAM
        logits = self.head(self.pool(f).flatten(1))
        return (logits, f) if return_features else logits


# ----------------------------------------------------------------------------
# Metrics
# ----------------------------------------------------------------------------
@torch.no_grad()
def predict(model, loader, device):
    """Return (probs [N,5], labels [N])."""
    model.eval()
    ps, ys = [], []
    for x, y in loader:
        x = x.to(device, non_blocking=True)
        with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
            logits = model(x)
        ps.append(torch.softmax(logits.float(), dim=1).cpu().numpy())
        ys.append(np.asarray(y))
    return np.concatenate(ps), np.concatenate(ys)


def quick_metrics(p, y):
    from sklearn.metrics import f1_score
    pred = p.argmax(1)
    return {"acc": float((pred == y).mean()),
            "macro_f1": float(f1_score(y, pred, average="macro", labels=list(range(len(CLASSES)))))}


def full_metrics(p, y, n_boot=1000, seed=42):
    """Test-set report: accuracy (+CI), per-class sens/spec/AUC, confusion matrix."""
    from sklearn.metrics import confusion_matrix, roc_auc_score
    k = len(CLASSES)
    pred = p.argmax(1)
    cm = confusion_matrix(y, pred, labels=list(range(k)))
    out = {"n": int(len(y)), "accuracy": float((pred == y).mean())}
    rng = np.random.default_rng(seed)
    accs = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        accs.append((pred[idx] == y[idx]).mean())
    out["accuracy_ci95"] = [float(np.percentile(accs, 2.5)), float(np.percentile(accs, 97.5))]
    per = {}
    for c, name in enumerate(CLASSES):
        tp = cm[c, c]
        fn = cm[c].sum() - tp
        fp = cm[:, c].sum() - tp
        tn = cm.sum() - tp - fn - fp
        yb = (y == c).astype(int)
        auc = float(roc_auc_score(yb, p[:, c])) if 0 < yb.sum() < len(yb) else None
        per[name] = {"n_pos": int(yb.sum()),
                     "sensitivity": float(tp / max(tp + fn, 1)),
                     "specificity": float(tn / max(tn + fp, 1)),
                     "auc_ovr": auc}
    out["per_class"] = per
    aucs = [v["auc_ovr"] for v in per.values() if v["auc_ovr"] is not None]
    out["macro_auc_ovr"] = float(np.mean(aucs)) if aucs else None
    out["confusion_matrix"] = {"labels": CLASSES, "rows_true_cols_pred": cm.tolist()}
    return out


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def make_loader(items, args, train, device):
    ds = NvDataset(items, args.img_size, train=train)
    return DataLoader(ds, batch_size=args.batch, shuffle=train, num_workers=args.workers,
                      pin_memory=device.type == "cuda", drop_last=train)


def subsample(items, n, seed):
    if not n or n >= len(items):
        return items
    rng = random.Random(seed)
    return rng.sample(items, n)


def make_fake_dataset(root, per_class=6, size=64):
    """Tiny random-JPG dataset with the real folder layout (for --smoke)."""
    from PIL import Image
    rng = np.random.default_rng(0)
    for split, sdir in SPLIT_DIRS.items():
        for folder in FOLDER_TO_CLASS:
            d = os.path.join(root, sdir, folder)
            os.makedirs(d, exist_ok=True)
            for i in range(per_class):
                a = rng.integers(0, 255, (size, size), dtype=np.uint8)
                Image.fromarray(a).save(os.path.join(d, f"{i}.jpg"))


def run_test(model, items, args, device, out_dir):
    loader = make_loader(items, args, train=False, device=device)
    p, y = predict(model, loader, device)
    m = full_metrics(p, y)
    path = os.path.join(out_dir, "test_metrics.json")
    with open(path, "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: m[k] for k in ("n", "accuracy", "accuracy_ci95", "macro_auc_ovr")}, indent=1))
    print("per-class sens/spec:")
    for name, v in m["per_class"].items():
        print(f"  {name:16s} sens {v['sensitivity']:.3f}  spec {v['specificity']:.3f}  auc {v['auc_ovr']}")
    print("saved", path)
    return m


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE, help="NeuroVision-CT dataset folder")
    ap.add_argument("--out", default="/kaggle/working/multidisease", help="output folder")
    ap.add_argument("--arch", default="mobilenet_v3_small",
                    choices=["mobilenet_v3_small", "mobilenet_v3_large"])
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--max-minutes", type=float, default=0,
                    help="stop after this many minutes (0 = no limit)")
    ap.add_argument("--limit", type=int, default=0,
                    help="use only N train + N/5 val images (quick test)")
    ap.add_argument("--no-pretrained", action="store_true")
    ap.add_argument("--resume", default="", help="path to last.pt to continue")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--smoke", action="store_true",
                    help="end-to-end test on a tiny random dataset (no real data needed)")
    ap.add_argument("--eval-test", action="store_true",
                    help="evaluate best.pt on the TEST split and exit (run once, at the end)")
    ap.add_argument("--ckpt", default="", help="checkpoint for --eval-test (default: <out>/best.pt)")
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device)

    if args.smoke:
        print("== SMOKE TEST (random tiny dataset) ==")
        tmp = tempfile.mkdtemp()
        make_fake_dataset(os.path.join(tmp, "data"))
        args.base = os.path.join(tmp, "data")
        args.out = os.path.join(tmp, "out")
        args.epochs, args.batch, args.workers, args.img_size = 1, 8, 0, 96
        args.no_pretrained = True

    os.makedirs(args.out, exist_ok=True)

    # ---- test-only mode ------------------------------------------------------
    if args.eval_test:
        ck_path = args.ckpt or os.path.join(args.out, "best.pt")
        ck = torch.load(ck_path, map_location=device)
        assert ck["classes"] == CLASSES, "class order mismatch between checkpoint and script"
        model = MultiNet(ck["arch"], pretrained=False).to(device)
        model.load_state_dict(ck["model"])
        args.img_size = ck["img_size"]
        run_test(model, list_split(args.base, "test"), args, device, args.out)
        return

    # ---- training ------------------------------------------------------------
    train_items = list_split(args.base, "train")
    val_items = list_split(args.base, "val")
    if args.limit:
        train_items = subsample(train_items, args.limit, args.seed)
        val_items = subsample(val_items, max(args.limit // 5, 50), args.seed)
    cnt = np.bincount([y for _, y in train_items], minlength=len(CLASSES))
    print(f"train={len(train_items)}  val={len(val_items)}  (test split is NOT used)")
    print("train per class:", dict(zip(CLASSES, cnt.tolist())))

    tl = make_loader(train_items, args, True, device)
    vl = make_loader(val_items, args, False, device)

    model = MultiNet(args.arch, pretrained=not args.no_pretrained).to(device)
    crit = nn.CrossEntropyLoss()  # dataset is balanced -> no class weights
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
            if i % 20 == 0:
                print(f"epoch {epoch+1} step {i}/{len(tl)} loss {run_loss/n:.4f} "
                      f"({(time.time()-t0)/60:.1f} min)")
            if args.max_minutes and (time.time() - t0) / 60 > args.max_minutes:
                break
        sched.step()

        p, y = predict(model, vl, device)
        qm = quick_metrics(p, y)
        rec = {"epoch": epoch + 1, "train_loss": run_loss / max(n, 1), "val": qm}
        history.append(rec)
        print(f"== epoch {epoch+1} val:", json.dumps(qm))

        state = {"model": model.state_dict(), "opt": opt.state_dict(),
                 "sched": sched.state_dict(), "epoch": epoch, "best": best,
                 "history": history, "classes": CLASSES, "arch": args.arch,
                 "img_size": args.img_size}
        if qm["macro_f1"] > best:
            best = qm["macro_f1"]
            state["best"] = best
            torch.save({"model": model.state_dict(), "classes": CLASSES,
                        "arch": args.arch, "img_size": args.img_size,
                        "val": qm, "epoch": epoch + 1},
                       os.path.join(args.out, "best.pt"))
            print(f"saved best.pt (val macro F1 {best:.4f})")
        torch.save(state, os.path.join(args.out, "last.pt"))
        with open(os.path.join(args.out, "history.json"), "w") as f:
            json.dump(history, f, indent=1)

        if args.max_minutes and (time.time() - t0) / 60 > args.max_minutes:
            print("time budget reached, stopping")
            break

    print("done. best val macro F1:", best)

    if args.smoke:  # also exercise the test path end to end
        print("== smoke: test evaluation ==")
        ck = torch.load(os.path.join(args.out, "best.pt"), map_location=device)
        model.load_state_dict(ck["model"])
        run_test(model, list_split(args.base, "test"), args, device, args.out)
        print("SMOKE TEST OK")


if __name__ == "__main__":
    main()