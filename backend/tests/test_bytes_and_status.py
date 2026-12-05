import io
import numpy as np
from PIL import Image
from app.pipeline.dicom_io import read_inputs
from app.modules.ct_multidisease import CTMultidiseaseModule


def test_png_bytes_without_filename_are_read_as_image():
    buf = io.BytesIO()
    Image.fromarray(np.full((16, 16), 100, dtype=np.uint8)).save(buf, format="PNG")
    volume = read_inputs([buf.getvalue()])
    assert volume.source == "image"
    assert volume.array.shape == (1, 16, 16)


def test_multidisease_never_uses_validated_status(tmp_path):
    module = CTMultidiseaseModule(tmp_path)
    findings = module._make_findings(np.asarray([0.9, 0.1, 0.1, 0.1, 0.1]))
    assert all(f.status == "screening" for f in findings)


def test_normal_is_never_a_positive_finding(tmp_path):
    import numpy as np
    from app.modules.ct_multidisease import CTMultidiseaseModule

    module = CTMultidiseaseModule(tmp_path)
    for study in ([0.0, 0.0, 0.0, 0.9, 0.7], [0.0, 0.0, 0.0, 0.0, 0.99]):
        findings = {f.id: f for f in module._make_findings(np.array(study))}
        assert findings["ct_normal"].positive is False
        assert findings["ct_normal"].probability == study[4]
        assert findings["ct_fracture"].positive is (study[3] >= 0.5)


def test_ich_uses_per_class_thresholds(tmp_path):
    import numpy as np
    from app.modules.ct_ich_cls import CTICHModule
    from app.modules.ct_multidisease import CTMultidiseaseModule

    module = CTICHModule(tmp_path)
    limits = np.array([module.class_thresholds[name] for name in module.classes])
    assert all(f.positive for f in module._make_findings(limits))
    assert not any(f.positive for f in module._make_findings(limits - 0.001))
    assert CTMultidiseaseModule(tmp_path).class_thresholds == {}


def test_registry_reuses_module_objects(tmp_path):
    from app.modules.registry import build_registry

    first = build_registry(tmp_path / "a")
    second = build_registry(tmp_path / "a")
    other = build_registry(tmp_path / "b")
    assert all(first[name] is second[name] for name in first)
    assert all(first[name] is not other[name] for name in first)
    first.clear()
    assert build_registry(tmp_path / "a")
