"""Groq LLM access.

The assignment names Groq's gemma2-9b-it, since decommissioned (see README). Until a GROQ_API_KEY is set the
module reports the LLM as unavailable and callers fall back to the
rule-based extractor in app/agent/fallback.py, so the whole LangGraph
workflow stays runnable and demonstrable offline.
"""

from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from typing import Any

from app.config import settings

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_llm():
    """Return a cached ChatGroq client, or None when no key is configured."""
    if not settings.llm_enabled:
        log.warning("GROQ_API_KEY not set - using rule-based fallback extraction.")
        return None

    from langchain_groq import ChatGroq

    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=settings.groq_temperature,
    )


def _strip_code_fence(text: str) -> str:
    """Models often wrap JSON in ```json ... ``` - remove it."""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    return (fenced.group(1) if fenced else text).strip()


def _first_json_object(text: str) -> str | None:
    """Return the first balanced {...} block, ignoring braces inside strings."""
    start = text.find("{")
    if start == -1:
        return None

    depth, in_string, escaped = 0, False, False
    for i, ch in enumerate(text[start:], start):
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def complete_json(system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
    """Ask the LLM for JSON and parse it. Returns None if unavailable/unparseable."""
    llm = get_llm()
    if llm is None:
        return None

    try:
        response = llm.invoke(
            [("system", system_prompt), ("human", user_prompt)]
        )
        raw = _strip_code_fence(str(response.content))
        candidate = _first_json_object(raw) or raw
        return json.loads(candidate)
    except Exception:  # noqa: BLE001 - never let a model error break the graph
        log.exception("LLM JSON call failed; falling back to rules.")
        return None


def complete_text(system_prompt: str, user_prompt: str) -> str | None:
    """Plain-text completion, used by the chat assistant."""
    llm = get_llm()
    if llm is None:
        return None
    try:
        return str(llm.invoke([("system", system_prompt), ("human", user_prompt)]).content)
    except Exception:  # noqa: BLE001
        log.exception("LLM text call failed.")
        return None
