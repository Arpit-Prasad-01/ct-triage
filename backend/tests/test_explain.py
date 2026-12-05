import io

import numpy as np
from PIL import Image

from app.pipeline.explain import cam_heatmap, load_cam_weights, overlay_png


def test_cam_is_relu_normalised_and_resized():
    features = np.asarray([[[1, -1], [2, 0]], [[2, 2], [0, 1]]], dtype=np.float32)
    weights = np.asarray([[1, -1]], dtype=np.float32)
    heatmap = cam_heatmap(features, weights, 0, (4, 4))
    assert heatmap.shape == (4, 4)
    assert heatmap.min() >= 0
    assert heatmap.max() <= 1
    assert heatmap.max() == 1


def test_cam_sidecar_and_overlay_are_png(tmp_path):
    np.save(tmp_path / "demo.cam.npy", np.ones((1, 2), dtype=np.float32))
    assert load_cam_weights(tmp_path, "demo").shape == (1, 2)
    png = overlay_png(np.zeros((4, 4), dtype=np.float32), np.ones((4, 4), dtype=np.float32))
    assert Image.open(io.BytesIO(png)).format == "PNG"
