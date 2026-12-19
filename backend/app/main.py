"""FastAPI application entry point."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import complaints, intake

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AIVOA - AI Customer Complaint Management System",
    description="API & FDF Quality Assurance Module",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(intake.router)
app.include_router(complaints.router)


@app.on_event("startup")
def on_startup() -> None:
    # Alembic owns the schema in production; this keeps local dev one command.
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "llm_enabled": settings.llm_enabled,
        "model": settings.groq_model if settings.llm_enabled else "rule-based fallback",
    }
