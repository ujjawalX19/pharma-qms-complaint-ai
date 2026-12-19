"""Database models.

The Complaint columns mirror the four sections of the "Log Customer
Complaint" form in the reference UI, so the agent's extraction output maps
onto the record one-to-one.
"""

from datetime import date, datetime, timezone
from enum import Enum

from sqlalchemy import Date, DateTime, Enum as SAEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ComplaintStatus(str, Enum):
    PENDING_TRIAGE = "Pending Triage"
    UNDER_INVESTIGATION = "Under Investigation"
    CAPA_ASSIGNED = "CAPA Assigned"
    CLOSED = "Closed"


class Severity(str, Enum):
    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"


class Priority(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class ComplaintType(str, Enum):
    """Complaint categories used in a pharmaceutical QMS."""

    PRODUCT_QUALITY = "Product Quality Defect"
    PACKAGING = "Packaging Defect"
    LABELLING = "Labelling Error"
    CONTAMINATION = "Contamination / Foreign Matter"
    ADVERSE_EVENT = "Adverse Event"
    SHORTAGE = "Short Supply / Quantity Discrepancy"
    DOCUMENTATION = "Documentation Error"
    OTHER = "Other"


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)

    # 1. Origin & customer details
    complaint_source: Mapped[str | None] = mapped_column(String(120))
    customer_name: Mapped[str | None] = mapped_column(String(255))

    # 2. Product & batch identification
    product_name: Mapped[str | None] = mapped_column(String(255))
    product_strength: Mapped[str | None] = mapped_column(String(120))
    batch_number: Mapped[str | None] = mapped_column(String(120), index=True)
    manufacturing_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    quantity_affected: Mapped[float | None] = mapped_column(Float)
    quantity_unit: Mapped[str | None] = mapped_column(String(16), default="kg")

    # 3. Complaint details
    complaint_type: Mapped[ComplaintType | None] = mapped_column(SAEnum(ComplaintType))
    complaint_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)

    # 4. Initial assessment & priority
    initial_severity: Mapped[Severity | None] = mapped_column(SAEnum(Severity))
    priority: Mapped[Priority | None] = mapped_column(SAEnum(Priority))

    status: Mapped[ComplaintStatus] = mapped_column(
        SAEnum(ComplaintStatus), default=ComplaintStatus.PENDING_TRIAGE
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    attachments: Mapped[list["Attachment"]] = relationship(
        back_populates="complaint", cascade="all, delete-orphan"
    )
    risk_assessment: Mapped["RiskAssessment | None"] = relationship(
        back_populates="complaint", cascade="all, delete-orphan", uselist=False
    )


class Attachment(Base):
    """The source document a complaint was extracted from."""

    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int | None] = mapped_column(ForeignKey("complaints.id"))
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str | None] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    complaint: Mapped["Complaint | None"] = relationship(back_populates="attachments")


class RiskAssessment(Base):
    """Output of the AI Copilot risk-assessment node."""

    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"), unique=True)

    risk_level: Mapped[str | None] = mapped_column(String(32))     # Critical/High/Medium/Low
    risk_score: Mapped[int | None] = mapped_column(Integer)         # 0-100
    rationale: Mapped[str | None] = mapped_column(Text)
    patient_safety_impact: Mapped[str | None] = mapped_column(Text)
    regulatory_reportable: Mapped[str | None] = mapped_column(String(16))  # Yes/No/Unclear
    recommended_actions: Mapped[str | None] = mapped_column(Text)   # newline-separated
    model_used: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    complaint: Mapped["Complaint"] = relationship(back_populates="risk_assessment")
