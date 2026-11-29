"""Classic CAM attention heatmaps; these are not segmentation masks."""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image


def cam_heatmap(features: np.ndarray, weights: np.ndarray, class_index: int, output_size: tuple[int, int]) -> np.ndarray:
    features = np.asarray(features, dtype=np.float32)
    weights = np.asarray(weights, dtype=np.float32)
    if features.ndim != 3 or weights.ndim != 2 or not (0 <= class_index < weights.shape[0]):
        raise ValueError("invalid CAM feature or weight shape")
    if features.shape[0] != weights.shape[1]:
        raise ValueError("CAM channels do not match classifier weights")
    heatmap = np.maximum(0.0, np.sum(features * weights[class_index, :, None, None], axis=0))
    high = float(heatmap.max())
    if high > 0:
        heatmap /= high
    image = Image.fromarray(np.clip(heatmap * 255, 0, 255).astype(np.uint8), mode="L")
    return np.asarray(image.resize(output_size, Image.Resampling.BILINEAR), dtype=np.float32) / 255.0


def load_cam_weights(models_dir: Path, model_group: str) -> np.ndarray | None:
    path = Path(models_dir) / f"{model_group}.cam.npy"
    return np.load(path) if path.exists() else None


def overlay_png(image: np.ndarray, heatmap: np.ndarray) -> bytes:
    base = np.asarray(image, dtype=np.float32)
    if base.ndim != 2 or heatmap.shape != base.shape:
        raise ValueError("image and heatmap must be matching 2D arrays")
    base = np.clip((base - base.min()) / max(float(np.ptp(base)), 1e-6), 0, 1)
    red = np.stack([base, base * 0.35, base * 0.35], axis=-1)
    colour = np.stack([heatmap, np.zeros_like(heatmap), 1 - heatmap], axis=-1)
    result = np.clip((1 - heatmap[..., None] * 0.65) * red + heatmap[..., None] * 0.65 * colour, 0, 1)
    output = io.BytesIO()
    Image.fromarray((result * 255).astype(np.uint8), mode="RGB").save(output, format="PNG")
    return output.getvalue()
