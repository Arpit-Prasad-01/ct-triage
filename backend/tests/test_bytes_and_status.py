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
