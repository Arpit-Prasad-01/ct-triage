from .base import ONNXClassificationModule


class CTMultidiseaseModule(ONNXClassificationModule):
    model_group = "ct_multidisease"
    classes = ("hemorrhage", "ischemic_stroke", "hydrocephalus", "skull_fracture", "normal")
    finding_ids = ("ct_ich_any", "ct_infarct", "ct_hydrocephalus", "ct_fracture", "ct_normal")
    modality = "CT"
    status = "screening"
    use_registry_status = False
    task = "multiclass"

    def _make_findings(self, study):
        findings = super()._make_findings(study)
        for finding in findings:
            # "Normal" is a class score, not a finding and never a clearance.
            if finding.id == "ct_normal":
                finding.positive = False
        return findings
