"""AI Complaint Intake Assistant endpoints.

POST /api/intake/upload  - a PDF/DOCX/TXT/EML complaint document
POST /api/intake/paste   - pasted complaint text or email
POST /api/intake/chat    - free-form questions about the current complaint
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import run_intake
from app.config import settings
from app.database import get_db
from app.models import Complaint
from app.schemas import ChatRequest, ChatResponse, IntakeResult, PasteRequest
from app.services.llm import complete_text
from app.services.parsing import UnsupportedDocument, extract_text

router = APIRouter(prefix="/api/intake", tags=["intake"])


def _find_duplicates(db: Session, batch_number: str | None) -> list[str]:
    """Bonus feature: flag existing complaints for the same batch."""
    if not batch_number:
        return []
    rows = db.execute(
        select(Complaint.complaint_number).where(Complaint.batch_number == batch_number)
    ).scalars().all()
    return list(rows)


def _to_result(state: dict, db: Session, source_filename: str | None) -> IntakeResult:
    fields = state.get("fields") or {}
    risk = state.get("risk") or {}
    return IntakeResult(
        fields=fields,
        risk=state.get("risk"),
        root_causes=state.get("root_causes") or [],
        capa=state.get("capa"),
        model_used=risk.get("model_used") or ("rule-based" if not state.get("used_llm") else None),
        missing_fields=state.get("missing_fields", []),
        completeness_score=state.get("completeness_score", 0),
        document_kind=state.get("document_kind"),
        source_filename=source_filename,
        used_llm=state.get("used_llm", False),
        trace=state.get("trace", []),
        errors=state.get("errors", []),
        duplicate_of=_find_duplicates(db, fields.get("batch_number")),
    )


@router.post("/upload", response_model=IntakeResult)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> IntakeResult:
    data = await file.read()

    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_bytes // (1024 * 1024)}MB limit.",
        )

    try:
        text = extract_text(file.filename or "upload", data)
    except UnsupportedDocument as exc:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface parse failures to the UI
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not read '{file.filename}': {exc}",
        ) from exc

    if not text:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No text layer found. Scanned images are out of scope for this build.",
        )

    state = run_intake(text, file.filename, "upload")
    return _to_result(state, db, file.filename)


@router.post("/paste", response_model=IntakeResult)
def paste_text(payload: PasteRequest, db: Session = Depends(get_db)) -> IntakeResult:
    state = run_intake(payload.text, None, "paste")
    return _to_result(state, db, None)


_CHAT_SYSTEM = """You are the AI Copilot inside a pharmaceutical QMS Customer
Complaint module. Answer the quality officer's question using only the
complaint data provided. Be concise and factual. If the data does not contain
the answer, say so plainly rather than guessing. Reply in plain sentences with
no Markdown: the chat panel shows text as is."""


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    context_parts = []
    if payload.fields:
        context_parts.append(
            "\n".join(
                f"- {k}: {v}"
                for k, v in payload.fields.model_dump().items()
                if v not in (None, "")
            )
        )
    if payload.context_text:
        context_parts.append(f"Original document:\n{payload.context_text[:6000]}")

    answer = complete_text(
        _CHAT_SYSTEM,
        f"Complaint data:\n{chr(10).join(context_parts) or '(none captured yet)'}"
        f"\n\nQuestion: {payload.question}",
    )

    if answer is None:
        return ChatResponse(
            answer=(
                "The AI assistant needs a Groq API key to answer questions. "
                "Add GROQ_API_KEY to backend/.env and restart the server. "
                "Document extraction and risk scoring still work without it."
            ),
            used_llm=False,
        )
    return ChatResponse(answer=answer.replace("**", ""), used_llm=True)
