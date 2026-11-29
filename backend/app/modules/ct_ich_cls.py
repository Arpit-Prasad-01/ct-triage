from .base import ONNXClassificationModule


class CTICHModule(ONNXClassificationModule):
    model_group = "ct_ich_cls"
    classes = ("any", "epidural", "intraparenchymal", "intraventricular", "subarachnoid", "subdural")
    finding_ids = (
        "ct_ich_any", "ct_ich_epidural", "ct_ich_intraparenchymal",
        "ct_ich_intraventricular", "ct_ich_subarachnoid", "ct_ich_subdural",
    )
    modality = "CT"
    task = "multilabel"
    threshold = 0.5

    def __init__(self, models_dir, agg="max"):
        super().__init__(models_dir, agg="max")
