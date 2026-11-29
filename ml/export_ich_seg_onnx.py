"""Export ct_ich_seg to the API contract: images -> mask_logits."""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

import numpy as np
import torch

from train_ich_seg import SmallUNet, seed_everything


def export(checkpoint_path: str | Path, out_dir: str | Path, input_size: int = 256, opset: int = 17, seed: int = 42, metrics_path: str = ""):
    seed_everything(seed)
    device = torch.device("cpu")
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model = SmallUNet(checkpoint.get("base_channels", 16)).eval()
    model.load_state_dict(checkpoint["model"])
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = output_dir / "ct_ich_seg.onnx"
    dummy = torch.randn(2, 3, input_size, input_size)
    torch.onnx.export(
        model, dummy, str(onnx_path), input_names=["images"], output_names=["mask_logits"],
        dynamic_axes={"images": {0: "N"}, "mask_logits": {0: "N"}}, opset_version=opset,
        dynamo=False,
    )
    import onnxruntime as ort
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    torch_output = model(dummy).detach().numpy()
    onnx_output = session.run(["mask_logits"], {"images": dummy.numpy()})[0]
    max_abs_diff = float(np.abs(torch_output - onnx_output).max())
    print(f"parity: max|diff| mask_logits={max_abs_diff:.2e}")
    if max_abs_diff >= 1e-3:
        raise AssertionError(f"ONNX parity failed: {max_abs_diff}")
    metrics = {}
    if metrics_path:
        metrics = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
    card = {
        "model_group": "ct_ich_seg",
        "version": "0.1",
        "trained_on": ["cq500_seg_private"],
        "input": {"size": [input_size, input_size], "channels": 3, "windows": ["brain", "subdural", "bone"]},
        "classes": ["hemorrhage"],
        "metrics": metrics,
        "int8": False,
        "latency_ms_per_slice_cpu": None,
        "date_trained": datetime.date.today().isoformat(),
        "parity_max_abs_diff": {"mask_logits": max_abs_diff},
        "notes": "Research prototype. Not clinically validated. Verify zoom order before volume use.",
    }
    card_path = output_dir / "ct_ich_seg.model_card.json"
    card_path.write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"saved {onnx_path}")
    print(f"saved {card_path}")
    return onnx_path, card_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--input-size", type=int, default=256)
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--metrics", default="")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    export(args.checkpoint, args.out, args.input_size, args.opset, args.seed, args.metrics)


if __name__ == "__main__":
    main()
