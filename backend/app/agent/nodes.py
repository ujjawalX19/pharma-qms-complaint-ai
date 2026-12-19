"""LangGraph node implementations.

Each node takes the ComplaintState and returns only the keys it changes.
Every LLM node degrades to the rule-based extractor in fallback.py, so the
graph produces a complete result whether or not a Groq key is present.
"""

from __future__ import annotations

from typing import Any

from app.agent import fallback
from app.agent.state import ComplaintState
from app.config import settings
from app.services.llm import complete_json

FORM_FIELDS = [
    "complaint_source", "customer_name",
    "product_name", "product_strength", "batch_number",
    "manufacturing_date", "expiry_date", "quantity_affected", "quantity_unit",
    "complaint_type", "complaint_date", "description",
    "initial_severity", "priority",
]

# Fields a complaint cannot be triaged without.
REQUIRED_FIELDS = [
    "customer_name", "product_name", "batch_number",
    "complaint_type", "description", "initial_severity",
]

_EXTRACT_SYSTEM = """You are a pharmaceutical Quality Management System assistant.
You read a customer complaint (email, letter, lab report or free text) about an
API or finished dosage form (FDF) product and extract structured data for the
Customer Complaint module of a QMS.

Return ONLY a JSON object with exactly these keys:
  complaint_source, customer_name, product_name, product_strength,
  batch_number, manufacturing_date, expiry_date, quantity_affected,
  quantity_unit, complaint_type, complaint_date, description,
  initial_severity, priority

Rules:
- Use null for anything not stated. Never invent a value.
- Dates must be YYYY-MM-DD.
- quantity_affected must be a number only; put its unit in quantity_unit.
- complaint_type must be one of: Product Quality Defect, Packaging Defect,
  Labelling Error, Contamination / Foreign Matter, Adverse Event,
  Short Supply / Quantity Discrepancy, Documentation Error, Other.
- initial_severity must be one of: Critical, Major, Minor.
  Critical = potential patient harm, contamination or sterility failure.
  Major = confirmed quality failure with no immediate patient harm.
  Minor = cosmetic or administrative issue.
- priority must be one of: High, Medium, Low.
- description is a factual 2-4 sentence summary of the complaint."""

_RISK_SYSTEM = """You are the AI Copilot of a pharmaceutical QMS, performing an
initial risk assessment on a customer complaint.

Return ONLY a JSON object with these keys:
  risk_level          one of Critical, High, Medium, Low
  risk_score          integer 0-100
  rationale           2-3 sentences explaining the score
  patient_safety_impact   1-2 sentences
  regulatory_reportable   one of Yes, No, Unclear
  recommended_actions     array of 3-6 short imperative next steps

Weigh patient safety first, then GMP impact, batch scope and regulatory
exposure. Be conservative: when the complaint suggests contamination,
sterility failure or an adverse event, treat it as Critical."""


def _note(state: ComplaintState, name: str) -> list[str]:
    return [*state.get("trace", []), name]


# Models answer "unknown" / "not specified" / "other" instead of null. Treated
# as absent so the rule-based inference fills the gap. complaint_type is
# exempt because "Other" is one of its legitimate enum values.
_FILLER = {
    "", "null", "none", "n/a", "na", "unknown", "not specified", "not stated",
    "not provided", "not mentioned", "other", "-", "tbd",
}


def _clean(field: str, value: Any) -> Any:
    if field == "complaint_type" or not isinstance(value, str):
        return value
    return None if value.strip().lower() in _FILLER else value.strip()


# --------------------------------------------------------------------------
# 1. ingest - normalise the incoming text
# --------------------------------------------------------------------------
def ingest(state: ComplaintState) -> dict[str, Any]:
    text = (state.get("raw_text") or "").strip()
    errors = list(state.get("errors", []))
    if not text:
        errors.append("No readable text found in the submitted document.")
    return {
        "raw_text": text,
        "document_kind": fallback.detect_document_kind(text),
        "trace": _note(state, "ingest"),
        "errors": errors,
        "used_llm": False,
    }


# --------------------------------------------------------------------------
# 2. extract - LLM structured extraction, rule-based fallback
# --------------------------------------------------------------------------
def extract(state: ComplaintState) -> dict[str, Any]:
    text = state.get("raw_text", "")
    if not text:
        return {"fields": {}, "trace": _note(state, "extract")}

    rule_based = fallback.extract_fields(text)
    used_llm = False

    parsed = complete_json(
        _EXTRACT_SYSTEM,
        f"Document kind: {state.get('document_kind')}\n\n---\n{text[:12000]}\n---",
    )
    if isinstance(parsed, dict):
        used_llm = True
        # Keep the model's answer, but fill any null it left from the rules.
        merged = {k: _clean(k, parsed.get(k)) for k in FORM_FIELDS}
        for key, value in rule_based.items():
            if merged.get(key) in (None, "", []) and value not in (None, ""):
                merged[key] = value
        fields = merged
    else:
        fields = {k: rule_based.get(k) for k in FORM_FIELDS}

    return {
        "fields": fields,
        "complaint_type": fields.get("complaint_type"),
        "used_llm": used_llm,
        "trace": _note(state, "extract"),
    }


# --------------------------------------------------------------------------
# 3. validate - completeness checker (bonus feature)
# --------------------------------------------------------------------------
def validate(state: ComplaintState) -> dict[str, Any]:
    fields = state.get("fields", {})
    missing = [f for f in REQUIRED_FIELDS if not fields.get(f)]
    score = round(100 * (len(REQUIRED_FIELDS) - len(missing)) / len(REQUIRED_FIELDS))
    return {
        "missing_fields": missing,
        "completeness_score": score,
        "trace": _note(state, "validate"),
    }


# --------------------------------------------------------------------------
# 4. risk_assess - AI Copilot Risk Assessment
# --------------------------------------------------------------------------
def risk_assess(state: ComplaintState) -> dict[str, Any]:
    text = state.get("raw_text", "")
    fields = state.get("fields", {})

    risk = complete_json(
        _RISK_SYSTEM,
        "Extracted complaint data:\n"
        + "\n".join(f"- {k}: {v}" for k, v in fields.items() if v)
        + f"\n\nOriginal text:\n{text[:6000]}",
    )

    if not isinstance(risk, dict) or "risk_level" not in risk:
        risk = fallback.assess_risk(text, fields)
        model_used = "rule-based"
    else:
        model_used = settings.groq_model
        risk.setdefault("recommended_actions", [])

    # The UI renders actions as a list; normalise whatever shape came back.
    actions = risk.get("recommended_actions")
    if isinstance(actions, str):
        risk["recommended_actions"] = [a.strip("-* ") for a in actions.splitlines() if a.strip()]

    risk["model_used"] = model_used
    return {"risk": risk, "trace": _note(state, "risk_assess")}


# --------------------------------------------------------------------------
# 5. root_cause - Root Cause Recommendation (bonus feature)
# --------------------------------------------------------------------------
_ROOT_CAUSE_SYSTEM = """You are a pharmaceutical QMS investigator proposing
root-cause hypotheses for a customer complaint, before any investigation has
run. Think in Ishikawa / 6M terms: Man, Machine, Material, Method,
Measurement, Environment.

Return ONLY a JSON object: {"root_causes": [ ... ]} where each entry has:
  category             one of Man, Machine, Material, Method, Measurement, Environment
  hypothesis           one sentence, specific to this product and defect
  confidence           one of High, Medium, Low
  investigation_step   the single record or check that would confirm or exclude it

Give 2-4 hypotheses, most likely first. These are hypotheses to investigate,
never stated conclusions."""


def root_cause(state: ComplaintState) -> dict[str, Any]:
    fields = state.get("fields", {})
    parsed = complete_json(
        _ROOT_CAUSE_SYSTEM,
        "Complaint:\n"
        + "\n".join(f"- {k}: {v}" for k, v in fields.items() if v)
        + f"\n\nOriginal text:\n{state.get('raw_text', '')[:4000]}",
    )

    causes = parsed.get("root_causes") if isinstance(parsed, dict) else None
    if not isinstance(causes, list) or not causes:
        causes = fallback.recommend_root_causes(fields)

    return {"root_causes": causes, "trace": _note(state, "root_cause")}


# --------------------------------------------------------------------------
# 6. capa - CAPA Recommendation (bonus feature)
# --------------------------------------------------------------------------
_CAPA_SYSTEM = """You are drafting a CAPA (Corrective And Preventive Action)
proposal for a pharmaceutical customer complaint, for a quality officer to
review and approve.

Return ONLY a JSON object with:
  corrective_actions   array of 2-4 actions that address this batch and lot
  preventive_actions   array of 2-4 actions that stop recurrence systemically
  effectiveness_check  one sentence on how effectiveness will be verified
  target_days          integer, the closure target in days
  owner                the function accountable, e.g. "Quality Assurance"

Corrective actions fix what already happened; preventive actions change the
system. Keep them specific and auditable, never generic."""


def capa(state: ComplaintState) -> dict[str, Any]:
    fields = state.get("fields", {})
    risk = state.get("risk", {}) or {}

    parsed = complete_json(
        _CAPA_SYSTEM,
        "Complaint:\n"
        + "\n".join(f"- {k}: {v}" for k, v in fields.items() if v)
        + f"\n\nRisk level: {risk.get('risk_level')} ({risk.get('risk_score')}/100)"
        + "\n\nRoot-cause hypotheses:\n"
        + "\n".join(
            f"- [{c.get('category')}] {c.get('hypothesis')}"
            for c in state.get("root_causes", [])
            if isinstance(c, dict)
        ),
    )

    if not isinstance(parsed, dict) or "corrective_actions" not in parsed:
        parsed = fallback.recommend_capa(fields, risk)

    return {"capa": parsed, "trace": _note(state, "capa_recommend")}
