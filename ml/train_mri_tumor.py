"""
train_mri_tumor.py - Brain MRI tumor 4-class classifier  |  Team Tensor, P1 (ML)

Dataset: Mendeley "Brain Tumor MRI Dataset" V5 (folders Train/ and Test/, one folder per class).
Classes (contract order): [glioma, meningioma, pituitary, no_tumor]   (folder "notumor" = no_tumor)

What this does (simple):
  1. Reads Train/ and Test/ folders. The dataset has NO validation folder, so we cut a
     validation set (10%) out of Train. To avoid the leakage we saw in NeuroVision-CT,
     near-duplicate images are grouped (perceptual hash) and a whole group goes either
     to train or to val, never both.
  2. Each JPG -> grayscale -> percentile normalise (1-99) -> copied to 3 channels ->
     resize IMG x IMG -> ImageNet normalise. (Same recipe the app should use for MRI.)
  3. Trains MobileNetV3 with softmax (one class per image).
  4. --eval-test (run ONCE at the end): test accuracy (+95% CI), per-class sens/spec/AUC,
     confusion matrix, AND a near-duplicate check test-vs-train saved in the json.

Run on Kaggle:
  smoke test (no data needed):  python train_mri_tumor.py --smoke
  tiny real run:                python train_mri_tumor.py --limit 500 --epochs 1
  full run:                     python train_mri_tumor.py --epochs 8 --max-minutes 120
  final test (once):            python train_mri_tumor.py --eval-test

Notes:
  - The TEST split is never used in training or model selection.
  - Head is ONE Linear layer on pooled features, so classic CAM works later (contract s.11).
  - Single-source dataset, mixed MRI sequences/planes: report as screening-level.
  - License: CC BY 4.0 (Mendeley Data, DOI 10.17632/zwr4ntf94j.5). Cite the dataset.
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

CLASSES = ["glioma", "meningioma", "pituitary", "no_tumor"]
FOLDER_TO_CLASS = {"glioma": "glioma", "meningioma": "meningioma",
                   "pituitary": "pituitary", "notumor": "no_tumor"}

DEFAULT_BASE = ("/kaggle/input/datasets/prasadarpit/epic-and-cscr-hospital-dataset/"
                "Epic and CSCR hospital Dataset")

IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
IMG_EXT = (".jpg", ".jpeg", ".png")
NEAR_DUP_BITS = 10      # perceptual-hash distance (of 256) at or below this = near-duplicate


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def list_split(base, split_dir):
    """Return list of (file_path, class_index) for 'Train' or 'Test'."""
    root = os.path.join(base, split_dir)
    items = []
    for folder, cname in FOLDER_TO_CLASS.items():
        d = os.path.join(root, folder)
        if not os.path.isdir(d):
            raise FileNotFoundError(f"missing folder: {d}")
        for fn in sorted(os.listdir(d)):
            if fn.lower().endswith(IMG_EXT):
                items.append((os.path.join(d, fn), CLASSES.index(cname)))
    return items


def load_gray(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32)


def percentile_norm(a):
    lo, hi = np.percentile(a, [1, 99])
    if hi <= lo:
        return np.zeros_like(a)
    return np.clip((a - lo) / (hi - lo), 0.0, 1.0).astype(np.float32)


class MriDataset(Dataset):
    def __init__(self, items, img_size, train):
        self.items = items
        self.img_size = img_size
        self.train = train

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        path, y = self.items[i]
        try:
            a = percentile_norm(load_gray(path))
            x = torch.from_numpy(a).unsqueeze(0).repeat(3, 1, 1)
        except Exception as e:  # bad file: black image, but tell us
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
# Near-duplicate tools (perceptual hash)
# ----------------------------------------------------------------------------
def ahash(path):
    """16x16 average hash -> 256 bits as float32 0/1."""
    from PIL import Image
    a = np.asarray(Image.open(path).convert("L").resize((16, 16)), dtype=np.float32)
    return (a > a.mean()).flatten().astype(np.float32)


def hash_items(items):
    return np.stack([ahash(p) for p, _ in items])


def hamming(A, B):
    """Hamming distance matrix between rows of A and B (0/1 float32)."""
    n = A.shape[1]
    return n - (A @ B.T + (1 - A) @ (1 - B).T)


def near_dup_groups(H, thr=NEAR_DUP_BITS, chunk=1000):
    """Group images whose hash distance <= thr (connected components)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(H)
    rows, cols = [], []
    for s in range(0, n, chunk):
        d = hamming(H[s:s + chunk], H)
        r, c = np.nonzero(d <= thr)
        rows.append(r + s)
        cols.append(c)
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    g = coo_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)), shape=(n, n))
    return connected_components(g, directed=False)[1]


def group_val_split(items, val_frac, seed):
    """Split items into (train, val); near-duplicate groups stay together; stratified by class."""
    H = hash_items(items)
    gid = near_dup_groups(H)
    y = np.array([c for _, c in items])
    rng = random.Random(seed)
    val_idx = set()
    for c in range(len(CLASSES)):
        # each group is assigned to its majority class
        groups = {}
        for i in np.nonzero(y == c)[0]:
            groups.setdefault(int(gid[i]), []).append(int(i))
        order = list(groups.values())
        rng.shuffle(order)
        target = max(1, int(round(val_frac * (y == c).sum())))
        got = 0
        for g in order:
            if got >= target:
                break
            val_idx.update(g)
            got += len(g)
    tr = [items[i] for i in range(len(items)) if i not in val_idx]
    va = [items[i] for i in sorted(val_idx)]
    n_groups = len(set(gid.tolist()))
    print(f"near-duplicate groups in train: {n_groups} groups for {len(items)} images "
          f"(group size > 1 means duplicates)")
    return tr, va


def leakage_check(train_items, test_items):
    """How many test images have a near-duplicate in train (by perceptual hash)."""
    Htr, Hte = hash_items(train_items), hash_items(test_items)
    mn = np.concatenate([hamming(Hte[s:s + 500], Htr).min(1) for s in range(0, len(Hte), 500)])
    return {"method": f"16x16 average hash, near-duplicate = distance <= {NEAR_DUP_BITS} of 256",
            "n_test": int(len(test_items)),
            "exact_hash_match": int((mn == 0).sum()),
            "near_duplicates": int((mn <= NEAR_DUP_BITS).sum()),
            "median_nearest_distance": float(np.median(mn))}


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------
class MriNet(nn.Module):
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
        c = m.classifier[0].in_features
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.head = nn.Linear(c, len(CLASSES))

    def forward(self, x, return_features=False):
        f = self.features(x)
        logits = self.head(self.pool(f).flatten(1))
        return (logits, f) if return_features else logits


# ----------------------------------------------------------------------------
# Metrics
# ----------------------------------------------------------------------------
@torch.no_grad()
def predict(model, loader, device):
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
            "macro_f1": float(f1_score(y, pred, average="macro",
                                       labels=list(range(len(CLASSES)))))}


def full_metrics(p, y, n_boot=1000, seed=42):
    from sklearn.metrics import confusion_matrix, roc_auc_score
    k = len(CLASSES)
    pred = p.argmax(1)
    cm = confusion_matrix(y, pred, labels=list(range(k)))
    out = {"n": int(len(y)), "accuracy": float((pred == y).mean())}
    rng = np.random.default_rng(seed)
    accs = [(pred[i] == y[i]).mean() for i in (rng.integers(0, len(y), len(y)) for _ in range(n_boot))]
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
    ds = MriDataset(items, args.img_size, train=train)
    return DataLoader(ds, batch_size=args.batch, shuffle=train, num_workers=args.workers,
                      pin_memory=device.type == "cuda", drop_last=train)


def subsample(items, n, seed):
    if not n or n >= len(items):
        return items
    return random.Random(seed).sample(items, n)


def make_fake_dataset(root, per_class_train=20, per_class_test=6, size=64):
    from PIL import Image
    rng = np.random.default_rng(0)
    for split, n in (("Train", per_class_train), ("Test", per_class_test)):
        for folder in FOLDER_TO_CLASS:
            d = os.path.join(root, split, folder)
            os.makedirs(d, exist_ok=True)
            for i in range(n):
                a = rng.integers(0, 255, (size, size), dtype=np.uint8)
                Image.fromarray(a).save(os.path.join(d, f"{i}.jpg"))


def run_test(model, train_items, test_items, args, device, out_dir):
    loader = make_loader(test_items, args, train=False, device=device)
    p, y = predict(model, loader, device)
    m = full_metrics(p, y)
    print("checking near-duplicates between Train and Test ...")
    m["leakage_check"] = leakage_check(train_items, test_items)
    path = os.path.join(out_dir, "test_metrics.json")
    with open(path, "w") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({k: m[k] for k in ("n", "accuracy", "accuracy_ci95", "macro_auc_ovr")}, indent=1))
    print("per-class sens/spec:")
    for name, v in m["per_class"].items():
        print(f"  {name:12s} sens {v['sensitivity']:.3f}  spec {v['specificity']:.3f}  auc {v['auc_ovr']}")
    print("leakage_check:", json.dumps(m["leakage_check"]))
    print("saved", path)
    return m


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE, help="dataset folder with Train/ and Test/")
    ap.add_argument("--out", default="/kaggle/working/mri_tumor", help="output folder")
    ap.add_argument("--arch", default="mobilenet_v3_small",
                    choices=["mobilenet_v3_small", "mobilenet_v3_large"])
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--val-frac", type=float, default=0.10)
    ap.add_argument("--max-minutes", type=float, default=0, help="stop after N minutes (0 = no limit)")
    ap.add_argument("--limit", type=int, default=0, help="use only N train images (quick test)")
    ap.add_argument("--no-pretrained", action="store_true")
    ap.add_argument("--resume", default="", help="path to last.pt to continue")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--smoke", action="store_true", help="end-to-end test on a tiny random dataset")
    ap.add_argument("--eval-test", action="store_true", help="evaluate best.pt on TEST and exit (run once)")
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

    if args.eval_test:
        ck = torch.load(args.ckpt or os.path.join(args.out, "best.pt"), map_location=device)
        assert ck["classes"] == CLASSES, "class order mismatch between checkpoint and script"
        model = MriNet(ck["arch"], pretrained=False).to(device)
        model.load_state_dict(ck["model"])
        args.img_size = ck["img_size"]
        run_test(model, list_split(args.base, "Train"), list_split(args.base, "Test"),
                 args, device, args.out)
        return

    all_train = list_split(args.base, "Train")
    if args.limit:
        all_train = subsample(all_train, args.limit, args.seed)
    train_items, val_items = group_val_split(all_train, args.val_frac, args.seed)
    cnt = np.bincount([y for _, y in train_items], minlength=len(CLASSES))
    print(f"train={len(train_items)}  val={len(val_items)}  (Test split is NOT used)")
    print("train per class:", dict(zip(CLASSES, cnt.tolist())))
    with open(os.path.join(args.out, "val_files.json"), "w") as f:
        json.dump([p for p, _ in val_items], f)

    tl = make_loader(train_items, args, True, device)
    vl = make_loader(val_items, args, False, device)

    model = MriNet(args.arch, pretrained=not args.no_pretrained).to(device)
    crit = nn.CrossEntropyLoss()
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
        history.append({"epoch": epoch + 1, "train_loss": run_loss / max(n, 1), "val": qm})
        print(f"== epoch {epoch+1} val:", json.dumps(qm))

        state = {"model": model.state_dict(), "opt": opt.state_dict(),
                 "sched": sched.state_dict(), "epoch": epoch, "best": best,
                 "history": history, "classes": CLASSES, "arch": args.arch,
                 "img_size": args.img_size}
        if qm["macro_f1"] > best:
            best = qm["macro_f1"]
            state["best"] = best
            torch.save({"model": model.state_dict(), "classes": CLASSES, "arch": args.arch,
                        "img_size": args.img_size, "val": qm, "epoch": epoch + 1},
                       os.path.join(args.out, "best.pt"))
            print(f"saved best.pt (val macro F1 {best:.4f})")
        torch.save(state, os.path.join(args.out, "last.pt"))
        with open(os.path.join(args.out, "history.json"), "w") as f:
            json.dump(history, f, indent=1)

        if args.max_minutes and (time.time() - t0) / 60 > args.max_minutes:
            print("time budget reached, stopping")
            break

    print("done. best val macro F1:", best)

    if args.smoke:
        print("== smoke: test evaluation ==")
        ck = torch.load(os.path.join(args.out, "best.pt"), map_location=device)
        model.load_state_dict(ck["model"])
        run_test(model, list_split(args.base, "Train"), list_split(args.base, "Test"),
                 args, device, args.out)
        print("SMOKE TEST OK")


if __name__ == "__main__":
    main()
