"""Standalone ct_ich_seg adapter; real weights are optional and never fabricated."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from app.errors import PipelineError

MEAN = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
STD = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
INPUT_SIZE = 256
DEFAULT_THRESHOLD = 0.80
EXPERIMENTAL_WARNING = (
    "ct_ich_seg is experimental/demo-only; a small or empty mask must not rule out bleed "
    "or lower urgency"
)
WINDOWS = ((80.0, 40.0), (200.0, 80.0), (2800.0, 600.0))


def preprocess_seg_hu(hu: np.ndarray) -> np.ndarray:
    """Match P1 preparation + training: HU -> windows -> uint8 -> normalize once."""
    hu = np.asarray(hu, dtype=np.float32)
    if hu.ndim != 3:
        raise ValueError(f"HU input must have shape (N,H,W), got {hu.shape}")
    try:
        import torch
        import torch.nn.functional as F
    except ImportError as exc:
        raise PipelineError("MODEL_ERROR", "Torch is required for ct_ich_seg preprocessing") from exc
    tensor = torch.from_numpy(hu)
    channels = torch.stack(
        [
            (tensor.clamp(level - width / 2.0, level + width / 2.0) - (level - width / 2.0)) / width
            for width, level in WINDOWS
        ],
        dim=1,
    )
    resized = F.interpolate(
        channels, size=(INPUT_SIZE, INPUT_SIZE), mode="bilinear", align_corners=False, antialias=True
    )
    uint8_images = (resized.clamp(0, 1) * 255).round().byte()
    normalized = (uint8_images.float() / 255.0 - torch.tensor(MEAN).view(3, 1, 1)) / torch.tensor(STD).view(3, 1, 1)
    return normalized.numpy().astype(np.float32)


def _resize_logits_align_corners_false(logits: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Bilinearly resize NCHW logits with PyTorch align_corners=False coordinates."""
    out_h, out_w = (int(size[0]), int(size[1]))
    if out_h <= 0 or out_w <= 0:
        raise ValueError(f"native size must be positive, got {size}")
    in_h, in_w = logits.shape[-2:]
    if (in_h, in_w) == (out_h, out_w):
        return logits
    y = np.maximum((np.arange(out_h, dtype=np.float32) + 0.5) * in_h / out_h - 0.5, 0.0)
    x = np.maximum((np.arange(out_w, dtype=np.float32) + 0.5) * in_w / out_w - 0.5, 0.0)
    y0 = np.floor(y).astype(np.int64).clip(0, in_h - 1)
    y1 = (y0 + 1).clip(0, in_h - 1)
    x0 = np.floor(x).astype(np.int64).clip(0, in_w - 1)
    x1 = (x0 + 1).clip(0, in_w - 1)
    wy = (y - y0).astype(np.float32)
    wx = (x - x0).astype(np.float32)
    top = logits[:, :, y0, :] * (1.0 - wy)[None, None, :, None]
    top += logits[:, :, y1, :] * wy[None, None, :, None]
    left = top[..., x0]
    right = top[..., x1]
    return left * (1.0 - wx)[None, None, None, :] + right * wx[None, None, None, :]


def postprocess_logits(
    logits: np.ndarray, native_size: tuple[int, int], threshold: float
) -> dict[str, np.ndarray | float | str]:
    logits = np.asarray(logits, dtype=np.float32)
    if logits.ndim != 4 or logits.shape[1] != 1:
        raise ValueError(f"logits must have shape (N,1,H,W), got {logits.shape}")
    native_logits = _resize_logits_align_corners_false(logits, native_size)
    probabilities = 1.0 / (1.0 + np.exp(-np.clip(native_logits, -60, 60)))
    mask = probabilities >= float(threshold)
    return {
        "mask_logits": native_logits,
        "mask": mask,
        "threshold": float(threshold),
        "status": "experimental/demo-only",
        "warning": EXPERIMENTAL_WARNING,
    }


class CTICHSegModule:
    model_group = "ct_ich_seg"
    input_name = "images"
    output_name = "mask_logits"

    def __init__(self, models_dir: Path, threshold: float = DEFAULT_THRESHOLD):
        self.models_dir = Path(models_dir)
        self.threshold = float(threshold)
        self._session = None

    @property
    def model_path(self) -> Path:
        return self.models_dir / "ct_ich_seg.onnx"

    def available(self) -> bool:
        return self.model_path.exists()

    def status(self) -> dict[str, object]:
        return {
            "model_group": self.model_group,
            "available": self.available(),
            "threshold": self.threshold,
            "input": "HU (N,H,W) -> ONNX images (N,3,256,256) float32",
            "output": "mask_logits (N,1,H,W), resized to caller native_size before threshold",
            "status": "experimental/demo-only",
            "warning": EXPERIMENTAL_WARNING,
        }

    def _load(self):
        if self._session is None:
            if not self.available():
                raise PipelineError("MODEL_ERROR", "Model ct_ich_seg is not available")
            try:
                import onnxruntime as ort

                self._session = ort.InferenceSession(
                    str(self.model_path), providers=["CPUExecutionProvider"]
                )
            except Exception as exc:
                raise PipelineError("MODEL_ERROR", "Could not load model ct_ich_seg") from exc
        return self._session

    def predict(
        self, hu: np.ndarray, native_size: tuple[int, int] = (INPUT_SIZE, INPUT_SIZE)
    ) -> dict[str, np.ndarray | float | str]:
        """Return resized logits and mask; no volume or urgency decision is made here."""
        model_input = preprocess_seg_hu(hu)
        session = self._load()
        try:
            output = session.run([self.output_name], {self.input_name: model_input})[0]
        except Exception as exc:
            raise PipelineError("MODEL_ERROR", "Inference failed for ct_ich_seg") from exc
        logits = np.asarray(output, dtype=np.float32)
        if logits.ndim != 4 or logits.shape[0] != model_input.shape[0] or logits.shape[1] != 1:
            raise PipelineError("MODEL_ERROR", "Unexpected ct_ich_seg output shape")
        return postprocess_logits(logits, native_size, self.threshold)
