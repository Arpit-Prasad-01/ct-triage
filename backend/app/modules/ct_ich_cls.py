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
    # RSNA validation thresholds (Youden J), same as ml/eval_external_cq500.py. Not tuned on CQ500.
    class_thresholds = {
        "any": 0.39404296875, "epidural": 0.055511474609375,
        "intraparenchymal": 0.402587890625, "intraventricular": 0.50537109375,
        "subarachnoid": 0.448486328125, "subdural": 0.51220703125,
    }

    def __init__(self, models_dir, agg="max"):
        super().__init__(models_dir, agg="max")
