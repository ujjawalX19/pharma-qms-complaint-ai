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
| Groq `gemma2-9b-it` | Wired | `backend/app/services/llm.py` — **needs your key** |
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

## Bonus features (4 of 6 from their list)

- Complaint Completeness Checker
- Duplicate Complaint Detection
- AI Risk Classification
- Complaint Summary (the `description` field is a model-written summary)

Not implemented: Root Cause Recommendation, CAPA Recommendation.

---

## Steps left — in order

### 1. Groq API key

1. Sign up at <https://console.groq.com>
2. Create an API key
3. Paste it into `backend/.env` as `GROQ_API_KEY=gsk_...`
4. Restart the backend

**Never commit `.env`.** It is gitignored; keep it that way.

### 2. Verify the LLM path

This has **not been exercised yet** — every test so far ran on the rule-based
fallback. Once the key is in:

```bash
curl http://localhost:8000/api/health     # expect "llm_enabled": true
```

Then run all three samples through the UI and confirm:

- The trace line reads `gemma2-9b-it`, not `rule-based fallback`
- Extraction still fills all 14 fields
- The risk card still renders (model JSON parsed cleanly)
- The chat box answers a question such as
  "Which batch is affected and why is this critical?"

If the model returns unparseable JSON the app silently falls back — so check
the trace line, not just that the screen looks right.

### 3. Push to GitHub

```bash
cd "D:/Sem 5/aivoa-complaint-system"
gh repo create aivoa-complaint-management --public --source=. --remote=origin --push
```

Then confirm `.env` is **not** in the repo:

```bash
git ls-files | grep -i env     # should show only .env.example
```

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
- Why is `gemma2-9b-it` a reasonable choice here, and when would you move to
  `llama-3.3-70b-versatile`?
