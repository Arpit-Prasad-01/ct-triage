"""
export_onnx.py - PyTorch checkpoint -> ONNX (+ CAM weights + model card)  |  Team Tensor, P1

What this does (simple):
  1. Loads best.pt of one model group (ICH / NeuroVision multi-disease / MRI tumor).
  2. Writes models/<group>.onnx with two outputs, as required by docs/API_CONTRACT.md s.11:
        images  (N,3,H,W)  ->  logits (N,num_classes)  and  features (N,C,h,w)
     ("features" = last conv map before global pooling, used for the CAM heatmap).
  3. Writes models/<group>.cam.npy = the Linear head weights, shape (num_classes, C).
  4. Checks PyTorch vs ONNX Runtime give the same numbers (parity check).
  5. Writes models/<group>.model_card.json (skeleton + any metrics json you pass in).

Usage (on Kaggle or laptop; needs torch, torchvision, onnx, onnxruntime):
  python export_onnx.py --group ct_ich_cls       --ckpt models/best.pt
  python export_onnx.py --group ct_multidisease  --ckpt /kaggle/working/multidisease/best.pt
  python export_onnx.py --group mri_tumor        --ckpt /kaggle/working/mri_tumor/best.pt
  python export_onnx.py --smoke                  # self-test with random weights, no data needed

Useful options:
  --src-dir   folder that holds train_ich_cls.py / train_multidisease.py / train_mri_tumor.py
              (default: the folder of this script)
  --out       output folder (default: models)
  --metrics-internal / --metrics-external   json files to embed in the model card
"""
import argparse
import datetime
import importlib
import json
import os
import sys
import tempfile

import numpy as np
import torch

# group -> (python module, model class, key that stores class names inside the checkpoint,
#           window description, training datasets, task)
GROUPS = {
    "ct_ich_cls": {
        "module": "train_ich_cls", "cls": "IchNet", "labels_key": "labels",
        "windows": ["brain", "subdural", "bone"], "task": "multilabel_sigmoid",
        "trained_on": ["rsna_ich_2019"],
    },
    "ct_multidisease": {
        "module": "train_multidisease", "cls": "MultiNet", "labels_key": "classes",
        "windows": ["replicated_grayscale"], "task": "multiclass_softmax",
        "trained_on": ["neurovision_ct"],
    },
    "mri_tumor": {
        "module": "train_mri_tumor", "cls": "MriNet", "labels_key": "classes",
        "windows": ["percentile_normalised_grayscale_replicated"], "task": "multiclass_softmax",
        "trained_on": ["mendeley_mri_tumor_v5"],
    },
}


class ExportWrapper(torch.nn.Module):
    """Model -> (logits, features). Keeps ONNX outputs exactly as the contract says."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, images):
        logits, feats = self.net(images, return_features=True)
        return logits, feats


def load_model(group, ckpt, src_dir, device="cpu"):
    cfg = GROUPS[group]
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    mod = importlib.import_module(cfg["module"])
    cls = getattr(mod, cfg["cls"])
    ck = torch.load(ckpt, map_location=device)
    labels = ck[cfg["labels_key"]]
    net = cls(ck["arch"], pretrained=False)
    net.load_state_dict(ck["model"])
    net.eval().to(device)
    return net, ck, labels


def export(group, ckpt, src_dir, out_dir, opset=17, metrics_internal="", metrics_external=""):
    import onnxruntime as ort
    cfg = GROUPS[group]
    os.makedirs(out_dir, exist_ok=True)
    net, ck, labels = load_model(group, ckpt, src_dir)
    size = int(ck["img_size"])
    wrapper = ExportWrapper(net).eval()
    dummy = torch.randn(2, 3, size, size)

    onnx_path = os.path.join(out_dir, f"{group}.onnx")
    kwargs = dict(input_names=["images"], output_names=["logits", "features"],
                  dynamic_axes={"images": {0: "N"}, "logits": {0: "N"}, "features": {0: "N"}},
                  opset_version=opset)
    try:  # legacy exporter is the most stable for CNNs
        torch.onnx.export(wrapper, dummy, onnx_path, dynamo=False, **kwargs)
    except TypeError:  # older torch has no dynamo argument
        torch.onnx.export(wrapper, dummy, onnx_path, **kwargs)
    print("saved", onnx_path)

    # ---- CAM weights: Linear head (num_classes, C) -------------------------------------
    cam = net.head.weight.detach().cpu().numpy().astype(np.float32)
    cam_path = os.path.join(out_dir, f"{group}.cam.npy")
    np.save(cam_path, cam)
    print("saved", cam_path, "shape", cam.shape)

    # ---- parity check: PyTorch vs ONNX Runtime -----------------------------------------
    x = torch.randn(3, 3, size, size)
    with torch.no_grad():
        t_logits, t_feats = wrapper(x)
    sess = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
    o_logits, o_feats = sess.run(["logits", "features"], {"images": x.numpy()})
    d_logits = float(np.abs(o_logits - t_logits.numpy()).max())
    d_feats = float(np.abs(o_feats - t_feats.numpy()).max())
    print(f"parity: max|diff| logits={d_logits:.2e}  features={d_feats:.2e}")
    assert d_logits < 1e-3 and d_feats < 1e-3, "ONNX output differs from PyTorch!"
    assert o_logits.shape == (3, len(labels)), f"logits shape {o_logits.shape}"
    assert cam.shape[0] == len(labels) and cam.shape[1] == o_feats.shape[1], "CAM shape mismatch"
    # CAM sanity: head(avgpool(features)) must equal logits  (this is why classic CAM works)
    recon = o_feats.mean(axis=(2, 3)) @ cam.T + net.head.bias.detach().numpy()
    d_cam = float(np.abs(recon - o_logits).max())
    print(f"CAM check: max|diff| head(pool(features)) vs logits = {d_cam:.2e}")
    assert d_cam < 1e-3, "features/cam do not reproduce logits"

    # ---- model card skeleton ------------------------------------------------------------
    def load_json(p):
        return json.load(open(p)) if p and os.path.exists(p) else None
    card = {
        "model_group": group, "version": "0.1",
        "trained_on": cfg["trained_on"],
        "input": {"size": [size, size], "channels": 3, "windows": cfg["windows"]},
        "task": cfg["task"],
        "classes": list(labels),
        "metrics": {"internal": load_json(metrics_internal),
                    "external_cq500": load_json(metrics_external)},
        "int8": False, "latency_ms_per_slice_cpu": None,
        "date_trained": datetime.date.today().isoformat(),
        "parity_max_abs_diff": {"logits": d_logits, "features": d_feats},
        "notes": "Research prototype. Not clinically validated.",
    }
    card_path = os.path.join(out_dir, f"{group}.model_card.json")
    with open(card_path, "w") as f:
        json.dump(card, f, indent=1)
    print("saved", card_path)
    return onnx_path


def smoke(src_dir):
    """Random-weights self-test for every group whose training script is present."""
    tmp = tempfile.mkdtemp()
    ok = 0
    for group, cfg in GROUPS.items():
        if not os.path.exists(os.path.join(src_dir, cfg["module"] + ".py")):
            print(f"[skip] {cfg['module']}.py not found in {src_dir}")
            continue
        if src_dir not in sys.path:
            sys.path.insert(0, src_dir)
        mod = importlib.import_module(cfg["module"])
        net = getattr(mod, cfg["cls"])("mobilenet_v3_small", pretrained=False)
        labels = mod.LABELS if cfg["labels_key"] == "labels" else mod.CLASSES
        ck = {"model": net.state_dict(), cfg["labels_key"]: labels,
              "arch": "mobilenet_v3_small", "img_size": 96}
        ck_path = os.path.join(tmp, f"{group}.pt")
        torch.save(ck, ck_path)
        print(f"== smoke: {group} ==")
        export(group, ck_path, src_dir, os.path.join(tmp, "models"))
        ok += 1
    assert ok > 0, "no training scripts found - use --src-dir"
    print(f"SMOKE TEST OK ({ok} group(s))")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=list(GROUPS))
    ap.add_argument("--ckpt", help="path to best.pt")
    ap.add_argument("--src-dir", default=here)
    ap.add_argument("--out", default="models")
    ap.add_argument("--opset", type=int, default=17)
    ap.add_argument("--metrics-internal", default="")
    ap.add_argument("--metrics-external", default="")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()

    if args.smoke:
        smoke(args.src_dir)
        return
    if not args.group or not args.ckpt:
        ap.error("--group and --ckpt are required (or use --smoke)")
    export(args.group, args.ckpt, args.src_dir, args.out, args.opset,
           args.metrics_internal, args.metrics_external)


if __name__ == "__main__":
    main()
