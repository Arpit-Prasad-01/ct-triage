"""Small ONNX Runtime adapter used by the model-group modules."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from app.errors import PipelineError
from app.pipeline.dicom_io import Volume
from app.pipeline.preprocess import preprocess_volume


def sigmoid(values):
    values = np.clip(values, -60, 60)
    return 1.0 / (1.0 + np.exp(-values))


def softmax(values):
    shifted = values - np.max(values, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


class ONNXClassificationModule:
    model_group = ""
    classes: tuple[str, ...] = ()
    finding_ids: tuple[str, ...] = ()
    modality = "CT"
    status = "screening"
    task = "multiclass"
    threshold = 0.5
    class_thresholds: dict[str, float] = {}
    use_registry_status = True

    def __init__(self, models_dir: Path, agg: str = "topk_mean"):
        self.models_dir = Path(models_dir)
        self.agg = agg
        self._session = None

    @property
    def model_path(self) -> Path:
        return self.models_dir / f"{self.model_group}.onnx"

    @property
    def card_path(self) -> Path:
        return self.models_dir / f"{self.model_group}.model_card.json"

    def available(self) -> bool:
        return self.model_path.exists()

    def version(self) -> str:
        if not self.available():
            return "unavailable"
        try:
            return str(json.loads(self.card_path.read_text(encoding="utf-8")).get("version", "unknown"))
        except (OSError, ValueError):
            return "unknown"

    def _load(self):
        if self._session is None:
            if not self.available():
                raise PipelineError("MODEL_ERROR", f"Model {self.model_group} is not available")
            try:
                import onnxruntime as ort
                self._session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
            except Exception as exc:
                raise PipelineError("MODEL_ERROR", f"Could not load model {self.model_group}") from exc
        return self._session

    def _aggregate(self, values: np.ndarray) -> np.ndarray:
        if self.agg == "max" or values.shape[0] == 1:
            return values.max(axis=0)
        k = max(1, min(3, values.shape[0]))
        return np.sort(values, axis=0)[-k:].mean(axis=0)

    def predict(self, vol: Volume):
        if vol.modality.upper() != self.modality:
            return []
        session = self._load()
        inputs, _ = preprocess_volume(vol, self.model_group)
        try:
            input_name = session.get_inputs()[0].name
            outputs = session.run(None, {input_name: inputs.astype(np.float32)})
            logits = np.asarray(outputs[0], dtype=np.float32)
            if logits.ndim != 2 or logits.shape[1] != len(self.classes):
                raise ValueError("unexpected logits shape")
            probabilities = sigmoid(logits) if self.task == "multilabel" else softmax(logits)
        except Exception as exc:
            raise PipelineError("MODEL_ERROR", f"Inference failed for {self.model_group}") from exc
        study = self._aggregate(probabilities)
        return self._make_findings(study)

    def _make_findings(self, study: np.ndarray):
        # Imported lazily so modules remain usable without importing Pydantic at startup.
        from app.schemas import Finding, FindingDetails
        findings = []
        for finding_id, class_name, probability in zip(self.finding_ids, self.classes, study):
            metadata = _REGISTRY_BY_ID.get(finding_id, {})
            positive = bool(float(probability) >= self.class_thresholds.get(class_name, self.threshold))
            findings.append(Finding(
                id=finding_id,
                name_en=metadata.get("name_en", class_name.replace("_", " ").title()),
                name_hi=metadata.get("name_hi", class_name),
                modality=self.modality,
                compartment=metadata.get("compartment", "parenchyma"),
                probability=float(probability),
                positive=positive,
                status=metadata.get("status", self.status) if self.use_registry_status else self.status,
                demo=False,
                details=FindingDetails(class_=class_name),
                has_overlay=False,
            ))
        return findings


_REGISTRY_BY_ID = {}
try:
    registry_path = Path(__file__).resolve().parents[3] / "shared" / "findings_registry.json"
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    _REGISTRY_BY_ID = {item["id"]: item for item in data.get("findings", [])}
except (OSError, ValueError, KeyError):
    pass
