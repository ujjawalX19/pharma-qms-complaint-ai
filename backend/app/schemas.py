"""Pydantic request/response models."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExtractedFields(BaseModel):
    """Mirrors the Log Customer Complaint form."""

    complaint_source: str | None = None
    customer_name: str | None = None
    product_name: str | None = None
    product_strength: str | None = None
    batch_number: str | None = None
    manufacturing_date: str | None = None
    expiry_date: str | None = None
    quantity_affected: float | None = None
    quantity_unit: str | None = "kg"
    complaint_type: str | None = None
    complaint_date: str | None = None
    description: str | None = None
    initial_severity: str | None = None
    priority: str | None = None


class RiskOut(BaseModel):
    risk_level: str | None = None
    risk_score: int | None = None
    rationale: str | None = None
    patient_safety_impact: str | None = None
    regulatory_reportable: str | None = None
    recommended_actions: list[str] = Field(default_factory=list)
    model_used: str | None = None


class RootCauseOut(BaseModel):
    category: str | None = None
    hypothesis: str | None = None
    confidence: str | None = None
    investigation_step: str | None = None


class CapaOut(BaseModel):
    corrective_actions: list[str] = Field(default_factory=list)
    preventive_actions: list[str] = Field(default_factory=list)
    effectiveness_check: str | None = None
    target_days: int | None = None
    owner: str | None = None


class IntakeResult(BaseModel):
    """What the AI Complaint Intake Assistant returns to the UI."""

    fields: ExtractedFields
    risk: RiskOut | None = None
    root_causes: list[RootCauseOut] = Field(default_factory=list)
    capa: CapaOut | None = None
    missing_fields: list[str] = Field(default_factory=list)
    completeness_score: int = 0
    document_kind: str | None = None
    source_filename: str | None = None
    used_llm: bool = False
    model_used: str | None = None
    trace: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    duplicate_of: list[str] = Field(default_factory=list)


class PasteRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)


class ComplaintCreate(ExtractedFields):
    """Payload sent when the user presses Save Complaint."""

    risk: RiskOut | None = None
    source_filename: str | None = None


class ComplaintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    complaint_number: str
    complaint_source: str | None
    customer_name: str | None
    product_name: str | None
    product_strength: str | None
    batch_number: str | None
    manufacturing_date: date | None
    expiry_date: date | None
    quantity_affected: float | None
    quantity_unit: str | None
    complaint_type: Any | None
    complaint_date: date | None
    description: str | None
    initial_severity: Any | None
    priority: Any | None
    status: Any
    created_at: datetime


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    context_text: str | None = None
    fields: ExtractedFields | None = None


class ChatResponse(BaseModel):
    answer: str
    used_llm: bool
