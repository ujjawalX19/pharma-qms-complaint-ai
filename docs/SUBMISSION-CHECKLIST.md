# Submission checklist — AIVOA Round 1

Submission form: <https://forms.gle/jdbgLTnuS6EAMSAP6>
(requires Google sign-in — open it yourself)

---

## Mandatory stack — compliance

| Requirement | Status | Where |
|---|---|---|
| React UI | Done | `frontend/src/` |
| Redux for state management | Done | `features/complaint`, `features/intake` |
| Python + FastAPI | Done | `backend/app/main.py` |
| LangGraph agent framework | Done | `backend/app/agent/graph.py` |
| Groq LLM | Done | `openai/gpt-oss-120b` — `gemma2-9b-it` is decommissioned, see README |
| MySQL / Postgres | Done | Postgres 16, verified |
| Google Inter font | Done | `frontend/index.html` |

## Functionality from the reference UI

| Feature | Status |
|---|---|
| Log Customer Complaint form, 4 sections | Done |
| "Awaiting AI extraction…" placeholders | Done |
| Pending Triage status chip | Done |
| Drag & drop PDF/DOCX/TXT/EML, 10MB cap | Done |
| Paste Complaint Text / Email | Done |
| Extraction progress indicator | Done (staged, documented) |
| AI assistant chat | Done — **needs your key to answer** |
| Form auto-population from extraction | Done |
| AI Copilot Risk Assessment | Done |
| Save Complaint | Done |

## Bonus features — all 6 from their list

- Complaint Completeness Checker
- Duplicate Complaint Detection
- AI Risk Classification
- Complaint Summary (the `description` field is a model-written summary)
- Root Cause Recommendation (`root_cause` node, Ishikawa/6M categories)
- CAPA Recommendation (`capa_recommend` node, corrective vs preventive)

Plus an AI Copilot chat grounded on the extracted complaint.

---

## Steps left — in order

### 1. Groq API key — DONE

Key is in `backend/.env` (gitignored). The LLM path is verified working.

**Rotate this key after the interview** if it was ever shared outside your
machine.

### 2. LLM path — VERIFIED

All three samples extract 14/14 fields through `openai/gpt-oss-120b`, risk
assessment parses, chat answers and correctly refuses to invent data that
isn't in the complaint.

Note for the interview: `gemma2-9b-it` is decommissioned and
`llama-3.3-70b-versatile` is not accessible on this key. Be ready to explain
this — it's a legitimate finding, not a shortcut. See README > Model selection.

### 3. Push to GitHub — DONE

Repository: <https://github.com/ujjawalX19/pharma-qms-complaint-ai> (public)

To push later changes:

```bash
cd "D:/Sem 5/aivoa-complaint-system"
git add -A && git commit -m "..." && git push
```

`.env` is gitignored and confirmed absent from the remote.

### 4. Record both videos

See `docs/VIDEO-SCRIPTS.md`. Upload to Google Drive or YouTube (unlisted) and
**set sharing to "anyone with the link"** — a link the reviewer cannot open
counts as not submitted.

### 5. Submit the form

Include the repo URL and both video links.

---

## Before you submit — final checks

- [ ] `git ls-files | grep -i env` shows only `.env.example`
- [ ] Repo clones and runs from the README on a clean folder
- [ ] Both video links open in a private/incognito window
- [ ] README's limitations section still matches what the code does
- [ ] You can explain `graph.py`, `nodes.py` and both Redux slices without notes

---

## Likely interview questions

Be ready for these — the doc says you may be asked to modify or extend the
solution live.

- Why LangGraph rather than a single prompt or a plain function chain?
- What does the conditional edge after `validate` protect against?
- Why two Redux slices instead of one?
- How would you add a Root Cause Recommendation node?
- The model returns malformed JSON in production — what happens, and how would
  you detect it rather than silently falling back?
- How would you make this 21 CFR Part 11 compliant?
- The assignment mandated `gemma2-9b-it`. What did you do when it turned out to
  be decommissioned, and how did you verify that?
