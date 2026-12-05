from types import SimpleNamespace

from app.pipeline.report import build_template_note
from app.pipeline.slm import generate_note
from app.schemas import Finding, FindingDetails, Metrics, Urgency


def test_template_note_contains_safety_text_and_is_short_for_whatsapp():
    finding = Finding(
        id="ct_ich_any", name_en="Intracranial hemorrhage", name_hi="रक्तस्राव", modality="CT",
        compartment="parenchyma", probability=0.9, positive=True, status="validated", details=FindingDetails(),
    )
    note = build_template_note([finding], Metrics(estimated_volume_cm3=2.5), Urgency(level="URGENT", label_en="", label_hi=""))
    assert "Radiologist review needed" in note.en
    assert "Research prototype" in note.en
    assert len(note.whatsapp) <= 400
    assert note.generator == "template"


def test_offline_slm_setting_always_uses_template():
    settings = SimpleNamespace(slm_enabled=True, offline=True, ollama_host="http://127.0.0.1:9", slm_model="dummy")
    note = generate_note([], Metrics(), Urgency(level="NORMAL", label_en="", label_hi=""), settings)
    assert note.generator == "template"
    assert note.schema_valid is True
