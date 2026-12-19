"""The LangGraph complaint-intake workflow.

    ingest -> extract -> validate -> risk_assess -> root_cause -> capa -> END

`validate` branches: when the document yielded nothing usable the graph
stops early instead of asking the model to assess an empty complaint.

root_cause and capa are the Root Cause Recommendation and CAPA
Recommendation bonus features; capa runs after root_cause because the
corrective actions are drafted against the proposed causes.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import capa, extract, ingest, risk_assess, root_cause, validate
from app.agent.state import ComplaintState


def _after_validate(state: ComplaintState) -> str:
    """Skip risk assessment when extraction produced essentially nothing."""
    if state.get("errors"):
        return "stop"
    return "stop" if state.get("completeness_score", 0) == 0 else "assess"


def build_graph():
    graph = StateGraph(ComplaintState)

    graph.add_node("ingest", ingest)
    graph.add_node("extract", extract)
    graph.add_node("validate", validate)
    graph.add_node("risk_assess", risk_assess)
    graph.add_node("root_cause", root_cause)
    # Node names may not collide with state keys, and "capa" is a state key.
    graph.add_node("capa_recommend", capa)

    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "validate")
    graph.add_conditional_edges(
        "validate", _after_validate, {"assess": "risk_assess", "stop": END}
    )
    graph.add_edge("risk_assess", "root_cause")
    graph.add_edge("root_cause", "capa_recommend")
    graph.add_edge("capa_recommend", END)

    return graph.compile()


@lru_cache(maxsize=1)
def get_graph():
    return build_graph()


def run_intake(raw_text: str, source_filename: str | None, source_kind: str) -> dict[str, Any]:
    """Execute the workflow and return the final state."""
    initial: ComplaintState = {
        "raw_text": raw_text,
        "source_filename": source_filename,
        "source_kind": source_kind,
        "trace": [],
        "errors": [],
    }
    return dict(get_graph().invoke(initial))
