from io import BytesIO

import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset
from PIL import Image

from app.pipeline.dicom_io import read_inputs


def make_dicom(z, value, instance, patient="secret"):
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = pydicom.uid.CTImageStorage
    meta.MediaStorageSOPInstanceUID = pydicom.uid.generate_uid()
    meta.ImplementationClassUID = pydicom.uid.generate_uid()
    ds = FileDataset("", {}, file_meta=meta, preamble=b"\0" * 128)
    ds.Modality = "CT"
    ds.PatientName = patient
    ds.PatientID = "ID-123"
    ds.Rows, ds.Columns = 2, 2
    ds.InstanceNumber = instance
    ds.ImagePositionPatient = [0, 0, z]
    ds.PixelSpacing = [0.5, 0.6]
    ds.SliceThickness = 5
    ds.RescaleSlope = 2
    ds.RescaleIntercept = -1000
    ds.BitsAllocated = 16
    ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 1
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.PixelData = (np.full((2, 2), value, dtype=np.int16)).tobytes()
    stream = BytesIO()
    ds.save_as(stream, write_like_original=False)
    return stream.getvalue()


def test_dicom_series_is_sorted_and_converted_to_hu():
    volume = read_inputs([make_dicom(10, 600, 2), make_dicom(5, 500, 1)])
    assert volume.modality == "CT"
    assert volume.source == "dicom"
    assert volume.array.shape == (2, 2, 2)
    assert volume.array[:, 0, 0].tolist() == [-0.0, 200.0]
    assert volume.spacing_mm == (5.0, 0.5, 0.6)
    assert "PatientName" not in volume.meta
    assert "PatientID" not in volume.meta


def test_single_image_is_a_valid_2d_volume():
    image = BytesIO()
    Image.fromarray(np.full((3, 4), 7, dtype=np.uint8)).save(image, format="PNG")
    image.name = "slice.png"
    volume = read_inputs([image])
    assert volume.source == "image"
    assert volume.modality == "MRI"
    assert volume.array.shape == (1, 3, 4)
    assert volume.spacing_mm == (None, None, None)
