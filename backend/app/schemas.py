"""Pydantic schemas. They match docs/API_CONTRACT.md sections 4 and 5 exactly."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class FindingDetails(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    slice_range: Optional[list[int]] = None
    class_: Optional[str] = Field(default=None, alias="class")
    extra: dict[str, Any] = Field(default_factory=dict)


class Finding(BaseModel):
    id: str
    name_en: str
    name_hi: str
    modality: str
    compartment: str
    probability: float
    positive: bool
    status: str
    demo: bool = False
    details: FindingDetails = Field(default_factory=FindingDetails)
    has_overlay: bool = False


class Series(BaseModel):
    num_slices: int
    spacing_mm: list[Optional[float]]
    source: str


class AspectsEstimate(BaseModel):
    score: Optional[int] = None
    label: str = "estimate - not validated"


class Metrics(BaseModel):
    model_config = ConfigDict(extra="allow")
    hemorrhage_detected: bool = False
    subtypes: list[str] = Field(default_factory=list)
    subtype_probabilities: dict[str, float] = Field(default_factory=dict)
    estimated_volume_cm3: Optional[float] = None
    slice_range: Optional[list[int]] = None
    midline_shift_flag: Optional[bool] = None
    midline_shift_mm_estimate: Optional[float] = None
    aspects_estimate: AspectsEstimate = Field(default_factory=AspectsEstimate)


class Urgency(BaseModel):
    level: str
    label_en: str
    label_hi: str


class Note(BaseModel):
    en: str
    hi: str
    whatsapp: str
    generator: str = "template"       # template | slm
    schema_valid: bool = True


class Latency(BaseModel):
    preprocess: float = 0.0
    inference: float = 0.0
    metrics: float = 0.0
    note: float = 0.0
    total: float = 0.0


class Disclaimer(BaseModel):
    en: str
    hi: str


class AnalysisResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    case_id: str
    modality: str
    series: Series
    findings: list[Finding]
    metrics: Metrics
    urgency: Urgency
    note: Note
    model_versions: dict[str, str] = Field(default_factory=dict)
    latency_ms: Latency = Field(default_factory=Latency)
    demo_mode: bool = False
    disclaimer: Disclaimer
    created_at: str
    warnings: list[str] = Field(default_factory=list)   # extra field: helpful messages for the UI

    def to_json_dict(self) -> dict:
        """Dict for JSON responses (uses the 'class' alias)."""
        return self.model_dump(by_alias=True, mode="json")


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
