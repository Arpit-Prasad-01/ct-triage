"""Template report text. Every numeric value comes from structured metrics."""
from __future__ import annotations

from ..schemas import Finding, Metrics, Note, Urgency


def build_template_note(findings: list[Finding], metrics: Metrics, urgency: Urgency) -> Note:
    positive = [finding for finding in findings if finding.positive]
    if positive:
        finding_text = "; ".join(f"{finding.name_en} ({finding.probability:.3f})" for finding in positive)
        finding_hi = " ; ".join(finding.name_hi for finding in positive)
    else:
        finding_text = "No positive finding detected"
        finding_hi = "कोई सकारात्मक निष्कर्ष नहीं मिला"
    volume = metrics.estimated_volume_cm3
    volume_text = "not calculated" if volume is None else f"{volume:.3f} cm3"
    en = (
        f"Urgency: {urgency.level}. Findings: {finding_text}. "
        f"Estimated volume: {volume_text}. Radiologist review needed. "
        "Research prototype for decision support only; treating physician must confirm."
    )
    hi = (
        f"प्राथमिकता: {urgency.level}। निष्कर्ष: {finding_hi}। अनुमानित आयतन: {volume_text}। "
        "रेडियोलॉजिस्ट की समीक्षा आवश्यक है। डॉक्टर सभी निष्कर्षों की पुष्टि करें।"
    )
    whatsapp = f"{urgency.level}: {finding_text}. Volume {volume_text}. Radiologist review needed."
    return Note(en=en, hi=hi, whatsapp=whatsapp[:400], generator="template", schema_valid=True)
