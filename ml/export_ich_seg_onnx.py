"""Export ct_ich_seg to the API contract: images -> mask_logits.

ONNX export itself does not require onnxruntime. If onnxruntime is absent,
parity is recorded as not run and the export still succeeds. Run the same
script later with --parity-check on a machine that has onnxruntime.
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

import numpy as np
import torch

from train_ich_seg import SmallUNet, seed_everything


def _load_model(checkpoint_path: str | Path, device: torch.device):
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model = SmallUNet(checkpoint.get("base_channels", 16)).eval().to(device)
    model.load_state_dict(checkpoint["model"])
    return model


def run_parity(checkpoint_path: str | Path, onnx_path: str | Path, input_size: int = 256, seed: int = 42):
    """Return measured parity, or a not-run result when ORT is unavailable."""
    try:
        import onnxruntime as ort
    except ImportError as exc:
        warning = f"onnxruntime not installed; parity not run: {exc}"
        print(f"WARNING: {warning}")
        return {"status": "not run", "max_abs_diff": None, "error": warning}
    seed_everything(seed)
    model = _load_model(checkpoint_path, torch.device("cpu"))
    dummy = torch.randn(2, 3, input_size, input_size)
    with torch.no_grad():
        torch_output = model(dummy).numpy()
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    onnx_output = session.run(["mask_logits"], {"images": dummy.numpy()})[0]
    max_abs_diff = float(np.abs(torch_output - onnx_output).max())
    print(f"parity: max|diff| mask_logits={max_abs_diff:.2e}")
    if max_abs_diff >= 1e-3:
        raise AssertionError(f"ONNX parity failed: {max_abs_diff}")
    return {"status": "passed", "max_abs_diff": max_abs_diff, "error": None}


def _write_card(card_path: Path, card: dict, parity: dict):
    card["parity_max_abs_diff"] = {"mask_logits": parity["max_abs_diff"]}
    card["parity_status"] = parity["status"]
    card["parity_error"] = parity["error"]
    card_path.write_text(json.dumps(card, indent=2), encoding="utf-8")


def export(checkpoint_path: str | Path, out_dir: str | Path, input_size: int = 256, opset: int = 17, seed: int = 42, metrics_path: str = ""):
    seed_everything(seed)
    device = torch.device("cpu")
    model = _load_model(checkpoint_path, device)
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = output_dir / "ct_ich_seg.onnx"
    dummy = torch.randn(2, 3, input_size, input_size)
    torch.onnx.export(
        model, dummy, str(onnx_path), input_names=["images"], output_names=["mask_logits"],
        dynamic_axes={"images": {0: "N"}, "mask_logits": {0: "N"}}, opset_version=opset,
        dynamo=False,
    )
    print(f"saved {onnx_path}")
    try:
        parity = run_parity(checkpoint_path, onnx_path, input_size, seed)
    except Exception:
        # A real parity mismatch is a hard export failure, not a warning.
        raise
    metrics = {}
    if metrics_path:
        metrics = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
    card = {
        "model_group": "ct_ich_seg",
        "version": "0.1",
        "trained_on": ["seg_cq500_zenodo_8063221"],
        "input": {"size": [input_size, input_size], "channels": 3, "windows": ["brain", "subdural", "bone"]},
        "classes": ["hemorrhage"],
        "metrics": metrics,
        "int8": False,
        "latency_ms_per_slice_cpu": None,
        "date_trained": datetime.date.today().isoformat(),
        "notes": "Research prototype. Not clinically validated. Zoom order is not verified; use only the zoom product for volume.",
    }
    card_path = output_dir / "ct_ich_seg.model_card.json"
    _write_card(card_path, card, parity)
    print(f"saved {card_path}")
    return onnx_path, card_path


def parity_check(checkpoint_path: str | Path, onnx_path: str | Path, card_path: str | Path, input_size: int = 256, seed: int = 42):
    card_file = Path(card_path)
    card = json.loads(card_file.read_text(encoding="utf-8"))
    parity = run_parity(checkpoint_path, onnx_path, input_size, seed)
    _write_card(card_file, card, parity)
    print(f"updated {card_file}")
    return parity


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--out", default="")
    parser.add_argument("--onnx", default="", help="Existing ONNX file for --parity-check")
    parser.add_argument("--card", default="", help="Model card to update for --parity-check")
    parser.add_argument("--parity-check", action="store_true", help="Run parity against an existing ONNX file and update its card")
    parser.add_argument("--input-size", type=int, default=256)
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--metrics", default="")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.parity_check:
        if not args.onnx or not args.card:
            parser.error("--parity-check requires --onnx and --card")
        parity_check(args.checkpoint, args.onnx, args.card, args.input_size, args.seed)
        return
    if not args.out:
        parser.error("--out is required for export")
    export(args.checkpoint, args.out, args.input_size, args.opset, args.seed, args.metrics)


if __name__ == "__main__":
    main()
