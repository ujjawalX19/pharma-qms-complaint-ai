"""Deterministic, rule-based extraction.

Used when no Groq key is configured, and as a safety net when the model
returns nothing usable. It keeps the end-to-end workflow demonstrable
without network access, and gives the LLM path something to be compared
against during the demo.
"""

from __future__ import annotations

import re
from typing import Any

# Label -> form field. Matches "Batch No.: X", "Batch Number - X", "Batch: X".
_LABEL_PATTERNS: dict[str, list[str]] = {
    "customer_name": [r"customer(?:\s*name)?", r"complainant", r"client", r"from"],
    "complaint_source": [r"source", r"received\s*via", r"channel"],
    "product_name": [r"product(?:\s*name)?", r"material", r"drug\s*product"],
    "product_strength": [r"strength", r"grade", r"potency", r"dosage"],
    "batch_number": [r"batch(?:\s*/?\s*lot)?(?:\s*(?:no|number|#))?", r"lot(?:\s*(?:no|number))?"],
    "manufacturing_date": [r"(?:mfg|manufactur\w*)(?:\s*date)?", r"date\s*of\s*manufacture"],
    "expiry_date": [r"exp(?:iry|\.)?(?:\s*date)?", r"use\s*by", r"best\s*before"],
    "quantity_affected": [r"quantity(?:\s*affected)?", r"qty(?:\s*affected)?", r"affected\s*quantity"],
    "complaint_date": [r"complaint\s*date", r"date\s*of\s*complaint", r"reported\s*on", r"date"],
}

_TYPE_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Contamination / Foreign Matter",
     ("contamin", "foreign", "particle", "particulate", "black spot", "fiber", "fibre", "insect")),
    ("Packaging Defect",
     # "cap" is deliberately absent: it matches "capsule" and "capacity".
     ("packag", "seal", "blister", "carton", "leak", "closure", "bottle",
      "damaged container")),
    ("Labelling Error",
     ("label", "mislabel", "artwork", "printing", "printed", "barcode",
      "text error", "insert")),
    ("Adverse Event",
     ("adverse", "side effect", "reaction", "hospitali", "patient harm", "injury")),
    ("Short Supply / Quantity Discrepancy",
     ("short supply", "shortage", "quantity discrepanc", "count mismatch", "missing unit")),
    ("Documentation Error",
     ("coa", "certificate of analysis", "document", "batch record", "paperwork")),
    ("Product Quality Defect",
     ("discolor", "discolour", "odour", "odor", "assay", "dissolution", "impurit",
      "out of specification", "oos", "degrad", "clump", "caking", "crack", "broken tablet")),
]

_SEVERITY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Critical", ("adverse", "hospitali", "death", "injury", "contamin", "sterility",
                  "recall", "patient harm", "life-threatening")),
    ("Major", ("out of specification", "oos", "impurit", "assay", "potency", "mislabel",
               "foreign", "seal integrity")),
]

_DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
    r"\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})\b"
)
_QTY_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|g|mg|l|ml|units?|tablets?|vials?|boxes|packs?)\b", re.I)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def _find_labelled(text: str, patterns: list[str]) -> str | None:
    """Find `Label: value` on one line, for any of the given label spellings."""
    for pattern in patterns:
        # Allow up to two qualifier words before the label ("Product Strength:",
        # "Date of Manufacture:"), but keep it near the line start so that prose
        # like "...observed in Batch PCM-2411-073" cannot masquerade as a label.
        match = re.search(
            rf"^[^\S\n]*(?:\w+[^\S\n]+){{0,2}}(?:{pattern})[^\S\n]*[:\-\u2013]\s*(.+)$",
            text,
            re.IGNORECASE | re.MULTILINE,
        )
        if match:
            value = match.group(1).strip().strip(".,;")
            if value and value.lower() not in {"n/a", "na", "none", "-", "tbd"}:
                return value[:255]
    return None


# "No adverse events have been reported" must not read as an adverse event.
_NEGATED_SAFETY = re.compile(
    r"\b(?:no|not|without|never|nor)\b[^.!?]{0,80}?"
    r"\b(adverse|injury|injuries|harm|hospitali\w*|death|fatal\w*|patient\s+complaint\w*)\b",
    re.IGNORECASE,
)


def _strip_negated_safety(text: str) -> str:
    """Drop sentences that explicitly deny a patient-safety event."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(s for s in sentences if not _NEGATED_SAFETY.search(s))


def _classify(text: str, table: list[tuple[str, tuple[str, ...]]], default: str) -> str:
    """Score every category by keyword hits and take the strongest.

    First-match-wins misreads documents that mention several categories -
    a labelling complaint almost always says "carton" too - so the category
    with the most distinct keyword matches wins, ties broken by table order.
    """
    lowered = text.lower()
    best_label, best_score = default, 0
    for label, keywords in table:
        score = sum(1 for k in keywords if k in lowered)
        if score > best_score:
            best_label, best_score = label, score
    return best_label


def detect_document_kind(text: str) -> str:
    lowered = text.lower()
    if _EMAIL_RE.search(text) and re.search(r"^(from|to|subject)\s*:", text, re.I | re.M):
        return "email"
    if "certificate of analysis" in lowered or "test report" in lowered:
        return "lab report"
    if re.search(r"dear\s+(sir|madam|team|[A-Z])", text, re.I):
        return "letter"
    return "other"


def extract_fields(text: str) -> dict[str, Any]:
    """Best-effort field extraction using labels, then keyword heuristics."""
    fields: dict[str, Any] = {key: _find_labelled(text, pats) for key, pats in _LABEL_PATTERNS.items()}

    # Quantity: split "25 kg" into value + unit.
    qty_raw = fields.get("quantity_affected")
    fields["quantity_unit"] = "kg"
    if qty_raw:
        match = _QTY_RE.search(str(qty_raw))
        if match:
            fields["quantity_affected"] = float(match.group(1).replace(",", "."))
            fields["quantity_unit"] = match.group(2).lower()
        else:
            digits = re.search(r"\d+(?:[.,]\d+)?", str(qty_raw))
            fields["quantity_affected"] = float(digits.group().replace(",", ".")) if digits else None
    elif (match := _QTY_RE.search(text)):
        fields["quantity_affected"] = float(match.group(1).replace(",", "."))
        fields["quantity_unit"] = match.group(2).lower()

    # Source: infer from the document shape when not stated outright.
    if not fields.get("complaint_source"):
        kind = detect_document_kind(text)
        fields["complaint_source"] = {
            "email": "Email",
            "letter": "Customer Letter",
            "lab report": "Lab Report",
        }.get(kind, "Direct Entry")

    # Dates: if a label did not catch them, take them in document order.
    loose_dates = _DATE_RE.findall(text)
    for key in ("complaint_date", "manufacturing_date", "expiry_date"):
        if not fields.get(key) and loose_dates:
            fields[key] = loose_dates.pop(0)

    fields["complaint_type"] = _classify(text, _TYPE_KEYWORDS, "Other")
    # Severity is scored on text with denied safety events removed.
    fields["initial_severity"] = _classify(
        _strip_negated_safety(text), _SEVERITY_KEYWORDS, "Minor"
    )
    fields["priority"] = {"Critical": "High", "Major": "Medium", "Minor": "Low"}[
        fields["initial_severity"]
    ]

    # Description: the longest paragraph is almost always the complaint body.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) > 60]
    fields["description"] = (
        max(paragraphs, key=len)[:4000] if paragraphs else text.strip()[:4000]
    )
    return fields


# Probable root causes per complaint category, in the vocabulary a pharma
# investigator would use (6M / Ishikawa categories).
_ROOT_CAUSES: dict[str, list[tuple[str, str, str]]] = {
    "Contamination / Foreign Matter": [
        ("Equipment", "Wear or shedding of gaskets, seals or sieves on the milling/micronisation train"),
        ("Environment", "Inadequate area segregation or HVAC filtration during processing"),
        ("Method", "Ineffective line clearance between batches"),
    ],
    "Packaging Defect": [
        ("Machine", "Sealing temperature, dwell time or pressure drifting out of validated range"),
        ("Material", "Incoming foil or film not meeting specification"),
        ("Method", "In-process seal integrity checks not performed at defined frequency"),
    ],
    "Labelling Error": [
        ("Method", "Superseded artwork version released to the printing operation"),
        ("Man", "Line clearance and label reconciliation not independently verified"),
        ("Measurement", "No barcode or vision check before carton release"),
    ],
    "Adverse Event": [
        ("Material", "Out-of-specification active content or impurity profile"),
        ("Method", "Process parameter excursion affecting dissolution or potency"),
    ],
    "Short Supply / Quantity Discrepancy": [
        ("Man", "Manual count error at packing or dispatch"),
        ("Method", "Reconciliation step not enforced before shipment release"),
    ],
    "Documentation Error": [
        ("Man", "Transcription error during batch record completion"),
        ("Method", "No independent second-person review of released documents"),
    ],
}

_DEFAULT_ROOT_CAUSES = [
    ("Method", "Procedure gap in the operation associated with the defect"),
    ("Man", "Training or verification gap at the point the defect was introduced"),
]


def recommend_root_causes(fields: dict[str, Any]) -> list[dict[str, Any]]:
    """Rank probable root causes for the complaint category."""
    entries = _ROOT_CAUSES.get(fields.get("complaint_type"), _DEFAULT_ROOT_CAUSES)
    confidence = ["High", "Medium", "Low"]
    return [
        {
            "category": cat,
            "hypothesis": text,
            "confidence": confidence[min(i, 2)],
            "investigation_step": f"Review {cat.lower()} records for batch "
            f"{fields.get('batch_number') or 'under investigation'} to confirm or exclude this cause.",
        }
        for i, (cat, text) in enumerate(entries)
    ]


def recommend_capa(fields: dict[str, Any], risk: dict[str, Any]) -> dict[str, Any]:
    """Draft a CAPA proposal sized to the assessed risk."""
    batch = fields.get("batch_number") or "the affected batch"
    high_risk = (risk.get("risk_score") or 0) >= 60

    corrective = [
        f"Quarantine all remaining stock of batch {batch} and reconcile distribution records.",
        "Complete the investigation and document the confirmed root cause.",
    ]
    preventive = [
        "Update the governing SOP to close the identified procedure gap.",
        "Retrain the affected operators and record training effectiveness.",
    ]
    if high_risk:
        corrective.insert(0, "Place the product on hold and notify the Qualified Person.")
        preventive.append("Add an in-process control with defined acceptance criteria at the failure point.")
        preventive.append("Extend the review to other batches produced on the same equipment train.")

    return {
        "corrective_actions": corrective,
        "preventive_actions": preventive,
        "effectiveness_check": (
            "Verify no recurrence across the next three commercial batches and review "
            "complaint trending at the following Quality Management Review."
        ),
        "target_days": 30 if high_risk else 60,
        "owner": "Quality Assurance",
    }


def assess_risk(text: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Score risk from severity, complaint type and patient-safety language."""
    severity = fields.get("initial_severity") or "Minor"
    score = {"Critical": 85, "Major": 60, "Minor": 30}.get(severity, 30)

    lowered = _strip_negated_safety(text).lower()
    if any(k in lowered for k in ("adverse", "hospitali", "injury", "death")):
        score += 10
    if any(k in lowered for k in ("sterile", "injection", "parenteral", "iv ")):
        score += 5
    if fields.get("quantity_affected") and float(fields["quantity_affected"]) > 100:
        score += 5
    score = max(0, min(100, score))

    level = "Critical" if score >= 80 else "High" if score >= 60 else "Medium" if score >= 40 else "Low"
    reportable = "Yes" if score >= 80 else "Unclear" if score >= 60 else "No"

    actions = [
        "Acknowledge receipt to the customer within 2 business days.",
        f"Retrieve and review the batch manufacturing record for {fields.get('batch_number') or 'the affected batch'}.",
        "Check retention samples against the complaint description.",
    ]
    if score >= 60:
        actions.insert(0, "Escalate to the Quality Head and open an investigation immediately.")
        actions.append("Evaluate the need for a field alert / regulatory notification.")
    if score >= 80:
        actions.append("Assess other batches for the same defect and consider a recall decision.")

    return {
        "risk_level": level,
        "risk_score": score,
        "rationale": (
            f"Classified as {fields.get('complaint_type')} with {severity.lower()} initial severity. "
            f"Score derived from complaint category, severity keywords and affected quantity."
        ),
        "patient_safety_impact": (
            "Potential direct patient impact; treat as safety-related until the investigation closes."
            if score >= 60
            else "No direct patient-safety signal identified in the complaint text."
        ),
        "regulatory_reportable": reportable,
        "recommended_actions": actions,
    }
