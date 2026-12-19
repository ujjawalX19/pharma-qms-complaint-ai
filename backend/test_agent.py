"""Smoke test: run the LangGraph workflow on a sample complaint."""
import json, pathlib
from app.agent.graph import run_intake

text = pathlib.Path("samples/complaint_email_contamination.txt").read_text(encoding="utf-8")
state = run_intake(text, "complaint_email_contamination.txt", "upload")

print("TRACE          :", " -> ".join(state.get("trace", [])))
print("USED LLM       :", state.get("used_llm"))
print("DOCUMENT KIND  :", state.get("document_kind"))
print("COMPLETENESS   :", state.get("completeness_score"), "% | missing:", state.get("missing_fields"))
print("\n--- EXTRACTED FIELDS ---")
for k, v in (state.get("fields") or {}).items():
    print(f"  {k:22} {v}")
print("\n--- RISK ASSESSMENT ---")
print(json.dumps(state.get("risk"), indent=2)[:1200])
