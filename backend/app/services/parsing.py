"""Extract plain text from uploaded complaint documents.

Per the assignment, production-grade OCR is not required: these are
text-layer extractors for PDF, DOCX, TXT and EML.
"""

from __future__ import annotations

import io
from email import policy
from email.parser import BytesParser
from pathlib import Path


class UnsupportedDocument(ValueError):
    pass


def _from_pdf(data: bytes) -> str:
    import pdfplumber

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n\n".join(page.extract_text() or "" for page in pdf.pages)


def _from_docx(data: bytes) -> str:
    import docx

    document = docx.Document(io.BytesIO(data))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _from_eml(data: bytes) -> str:
    message = BytesParser(policy=policy.default).parsebytes(data)
    header = "\n".join(
        f"{name}: {message[name]}"
        for name in ("From", "To", "Subject", "Date")
        if message[name]
    )
    body = message.get_body(preferencelist=("plain", "html"))
    text = body.get_content() if body else ""
    return f"{header}\n\n{text}".strip()


def _from_txt(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


_EXTRACTORS = {
    ".pdf": _from_pdf,
    ".docx": _from_docx,
    ".eml": _from_eml,
    ".txt": _from_txt,
}


def extract_text(filename: str, data: bytes) -> str:
    """Dispatch on file extension and return the document's text."""
    suffix = Path(filename).suffix.lower()
    extractor = _EXTRACTORS.get(suffix)
    if extractor is None:
        raise UnsupportedDocument(
            f"Unsupported file type '{suffix}'. Allowed: {', '.join(_EXTRACTORS)}"
        )
    return extractor(data).strip()
