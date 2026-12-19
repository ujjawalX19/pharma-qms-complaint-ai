"""Shared state passed between LangGraph nodes."""

from __future__ import annotations

from typing import Any, TypedDict


class ComplaintState(TypedDict, total=False):
    # --- input ---
    raw_text: str
    source_filename: str | None
    source_kind: str            # "upload" | "paste"

    # --- node outputs ---
    document_kind: str          # email | letter | lab report | other
    complaint_type: str | None
    fields: dict[str, Any]      # maps onto the Log Customer Complaint form
    missing_fields: list[str]
    completeness_score: int     # 0-100
    risk: dict[str, Any]        # AI Copilot risk assessment
    root_causes: list[dict[str, Any]]   # ranked root-cause hypotheses
    capa: dict[str, Any]        # corrective and preventive action proposal

    # --- bookkeeping ---
    used_llm: bool
    trace: list[str]            # node names in execution order, for the demo
    errors: list[str]
