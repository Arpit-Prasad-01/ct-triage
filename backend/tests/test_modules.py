import json

import numpy as np
import onnx
import pytest
from onnx import TensorProto, helper

from app.pipeline.dicom_io import Volume
from app.modules.ct_ich_cls import CTICHModule
from app.modules.ct_multidisease import CTMultidiseaseModule


def write_constant_model(path, output):
    inputs = helper.make_tensor_value_info("images", TensorProto.FLOAT, [2, 3, 224, 224])
    outputs = helper.make_tensor_value_info("logits", TensorProto.FLOAT, list(output.shape))
    tensor = helper.make_tensor("constant_logits", TensorProto.FLOAT, output.shape, output.flatten().tolist())
    graph = helper.make_graph([helper.make_node("Constant", [], ["logits"], value=tensor)], "dummy", [inputs], [outputs])
    model = helper.make_model(graph, opset_imports=[helper.make_operatorsetid("", 13)], ir_version=9)
    onnx.save(model, path)


def test_missing_model_is_not_replaced_with_fake_upload_prediction(tmp_path):
    module = CTICHModule(tmp_path)
    assert module.available() is False
    assert module.version() == "unavailable"


def test_dummy_ich_model_runs_sigmoid_and_max_aggregation(tmp_path):
    logits = np.asarray([[4, -4, -4, -4, -4, -4], [-4, -4, 4, -4, -4, -4]], dtype=np.float32)
    write_constant_model(tmp_path / "ct_ich_cls.onnx", logits)
    (tmp_path / "ct_ich_cls.model_card.json").write_text(json.dumps({"version": "dummy"}))
    module = CTICHModule(tmp_path)
    volume = Volume("CT", np.zeros((2, 8, 8), dtype=np.float32), (1, 1, 1), "demo")
    findings = module.predict(volume)
    assert findings[0].positive is True
    assert findings[2].positive is True
    assert findings[0].status == "validated"
    assert module.version() == "dummy"


def test_multidisease_has_softmax_probabilities(tmp_path):
    logits = np.asarray([[0, 0, 0, 0, 4], [0, 0, 0, 0, 4]], dtype=np.float32)
    write_constant_model(tmp_path / "ct_multidisease.onnx", logits)
    module = CTMultidiseaseModule(tmp_path, agg="topk_mean")
    volume = Volume("CT", np.zeros((2, 8, 8), dtype=np.float32), (1, 1, 1), "demo")
    findings = module.predict(volume)
    assert findings[-1].probability > 0.9
    assert sum(f.probability for f in findings) == pytest.approx(1.0)
