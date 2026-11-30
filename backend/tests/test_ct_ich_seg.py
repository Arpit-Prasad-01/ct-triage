import numpy as np
import onnx
import torch
import torch.nn.functional as F
from onnx import TensorProto, helper
import pytest

from app.errors import PipelineError
from app.modules.ct_ich_seg import (
    CTICHSegModule,
    _resize_logits_align_corners_false,
    preprocess_seg_hu,
)
from app.pipeline.dicom_io import Volume
from app.pipeline.preprocess import preprocess_volume


def write_dynamic_seg_model(path, height=128, width=128):
    inputs = helper.make_tensor_value_info("images", TensorProto.FLOAT, ["N", 3, 256, 256])
    outputs = helper.make_tensor_value_info("mask_logits", TensorProto.FLOAT, ["N", 1, height, width])
    graph = helper.make_graph(
        [
            helper.make_node("ReduceMean", ["images"], ["gray"], axes=[1], keepdims=1),
            helper.make_node("AveragePool", ["gray"], ["mask_logits"], kernel_shape=[2, 2], strides=[2, 2]),
        ],
        "dynamic_segmentation",
        [inputs],
        [outputs],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_operatorsetid("", 13)], ir_version=9)
    onnx.save(model, path)


def p1_source_preprocess(hu):
    """Independent test reference for prepare_seg_data.py + train_ich_seg.py."""
    tensor = torch.from_numpy(np.asarray(hu, dtype=np.float32))
    windows = [(80.0, 40.0), (200.0, 80.0), (2800.0, 600.0)]
    channels = torch.stack(
        [
            (tensor.clamp(level - width / 2.0, level + width / 2.0) - (level - width / 2.0)) / width
            for width, level in windows
        ],
        dim=1,
    )
    resized = F.interpolate(channels, size=(256, 256), mode="bilinear", align_corners=False, antialias=True)
    uint8_images = (resized.clamp(0, 1) * 255).round().byte()
    mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
    return ((uint8_images.float() / 255.0 - mean) / std).numpy()


def test_missing_segmentation_model_is_unavailable(tmp_path):
    module = CTICHSegModule(tmp_path)
    assert module.available() is False
    assert module.status()["available"] is False
    assert module.status()["threshold"] == 0.80
    assert module.status()["status"] == "experimental/demo-only"
    assert "must not" in module.status()["warning"]
    with pytest.raises(PipelineError, match="not available"):
        module.predict(np.zeros((1, 256, 256), dtype=np.float32))


def test_resize_matches_torch_align_corners_false_for_all_requested_shapes():
    rng = np.random.default_rng(7)
    for source_size, native_size in [((128, 128), (256, 256)), ((256, 256), (512, 512)), ((7, 11), (13, 5))]:
        logits = rng.normal(size=(2, 1, *source_size)).astype(np.float32)
        actual = _resize_logits_align_corners_false(logits, native_size)
        expected = F.interpolate(torch.from_numpy(logits), size=native_size, mode="bilinear", align_corners=False).numpy()
        np.testing.assert_allclose(actual, expected, rtol=1e-5, atol=1e-5)


def test_input_size_is_enforced_by_seg_preprocessing(tmp_path):
    module = CTICHSegModule(tmp_path)
    with pytest.raises(ValueError, match="HU input"):
        module.predict(np.zeros((1, 3, 224, 224), dtype=np.float32))


def test_dynamic_batch_native_size_threshold_and_warning(tmp_path):
    write_dynamic_seg_model(tmp_path / "ct_ich_seg.onnx")
    module = CTICHSegModule(tmp_path)
    hu = np.full((30, 256, 256), 40.0, dtype=np.float32)
    for batch in (1, 2, 5, 30):
        result = module.predict(hu[:batch], native_size=(512, 512))
        assert result["mask_logits"].shape == (batch, 1, 512, 512)
        assert result["mask"].shape == (batch, 1, 512, 512)
        assert result["threshold"] == 0.80
        assert result["status"] == "experimental/demo-only"
        assert "small or empty mask" in result["warning"]
    result = module.predict(hu[:1], native_size=(300, 500))
    assert result["mask"].shape == (1, 1, 300, 500)


def test_seg_preprocessing_matches_p1_source_and_differs_from_classifier_pipeline():
    hu = np.arange(2 * 48 * 40, dtype=np.float32).reshape(2, 48, 40) - 900.0
    expected = p1_source_preprocess(hu)
    actual = preprocess_seg_hu(hu)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=0)

    classifier_path, _ = preprocess_volume(
        Volume("CT", hu, (1.0, 1.0, 1.0), "synthetic"), model_group="ct_ich_cls"
    )
    assert classifier_path.shape == (2, 3, 224, 224)
    assert actual.shape == (2, 3, 256, 256)
    assert not np.array_equal(actual, classifier_path)
