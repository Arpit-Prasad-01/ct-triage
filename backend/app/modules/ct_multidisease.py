from .base import ONNXClassificationModule


class CTMultidiseaseModule(ONNXClassificationModule):
    model_group = "ct_multidisease"
    classes = ("hemorrhage", "ischemic_stroke", "hydrocephalus", "skull_fracture", "normal")
    finding_ids = ("ct_ich_any", "ct_infarct", "ct_hydrocephalus", "ct_fracture", "ct_normal")
    modality = "CT"
    status = "screening"
    use_registry_status = False
    task = "multiclass"
