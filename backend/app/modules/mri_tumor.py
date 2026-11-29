from .base import ONNXClassificationModule


class MRITumorModule(ONNXClassificationModule):
    model_group = "mri_tumor"
    classes = ("glioma", "meningioma", "pituitary", "no_tumor")
    finding_ids = ("mri_tumor_glioma", "mri_tumor_meningioma", "mri_tumor_pituitary", "mri_tumor_no_tumor")
    modality = "MRI"
    status = "screening"
    use_registry_status = False
    task = "multiclass"
