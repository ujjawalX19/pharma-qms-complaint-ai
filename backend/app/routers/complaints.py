"""Complaint record endpoints (the Save Complaint button and the log)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint, ComplaintStatus, ComplaintType, Priority, RiskAssessment, Severity
from app.schemas import ComplaintCreate, ComplaintOut

router = APIRouter(prefix="/api/complaints", tags=["complaints"])

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%d %B %Y", "%B %d, %Y")


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _coerce_enum(enum_cls, value: str | None):
    """Match an incoming string to an enum member by value, case-insensitively."""
    if not value:
        return None
    for member in enum_cls:
        if member.value.lower() == str(value).strip().lower():
            return member
    return None


def _next_complaint_number(db: Session) -> str:
    year = datetime.now().year
    count = db.execute(select(func.count(Complaint.id))).scalar_one()
    return f"CC-{year}-{count + 1:04d}"


@router.post("", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)) -> Complaint:
    complaint = Complaint(
        complaint_number=_next_complaint_number(db),
        complaint_source=payload.complaint_source,
        customer_name=payload.customer_name,
        product_name=payload.product_name,
        product_strength=payload.product_strength,
        batch_number=payload.batch_number,
        manufacturing_date=_parse_date(payload.manufacturing_date),
        expiry_date=_parse_date(payload.expiry_date),
        quantity_affected=payload.quantity_affected,
        quantity_unit=payload.quantity_unit or "kg",
        complaint_type=_coerce_enum(ComplaintType, payload.complaint_type),
        complaint_date=_parse_date(payload.complaint_date),
        description=payload.description,
        initial_severity=_coerce_enum(Severity, payload.initial_severity),
        priority=_coerce_enum(Priority, payload.priority),
        status=ComplaintStatus.PENDING_TRIAGE,
    )

    if payload.risk:
        complaint.risk_assessment = RiskAssessment(
            risk_level=payload.risk.risk_level,
            risk_score=payload.risk.risk_score,
            rationale=payload.risk.rationale,
            patient_safety_impact=payload.risk.patient_safety_impact,
            regulatory_reportable=payload.risk.regulatory_reportable,
            recommended_actions="\n".join(payload.risk.recommended_actions or []),
            model_used=payload.risk.model_used,
        )

    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=list[ComplaintOut])
def list_complaints(db: Session = Depends(get_db)) -> list[Complaint]:
    return list(
        db.execute(select(Complaint).order_by(Complaint.created_at.desc())).scalars().all()
    )


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: int, db: Session = Depends(get_db)) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    return complaint
