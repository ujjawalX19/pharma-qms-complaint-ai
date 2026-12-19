# AI-Powered Customer Complaint Management System

Customer Complaint module for a pharmaceutical Quality Management System (QMS),
covering API and FDF manufacturing. A quality officer drops in a complaint
document — PDF, DOCX, TXT or EML — or pastes an email, and a LangGraph agent
extracts the complaint into the **Log Customer Complaint** form and produces an
**AI Copilot Risk Assessment**.

Built for the AIVOA Round 1 AI Product Engineer (Interns) assignment.

---

## Why a complaint module matters

Under GMP, a manufacturer must record, investigate and trend every customer
complaint about a marketed batch (21 CFR 211.198, EU GMP Chapter 8). The
bottleneck is intake: complaints arrive as unstructured emails, scanned letters
and distributor portal exports, and a human retypes them into the QMS. Fields
get missed, severity is judged inconsistently, and duplicate reports about the
same batch are logged as separate investigations.

This system automates that intake step. The agent reads the document, maps it
onto the QMS fields, flags what is missing before the record is saved, checks
whether the batch has already been complained about, and gives the reviewer a
first-pass risk assessment to accept or override. A human still owns the
decision — every extracted field stays editable.

---

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React 18 + Redux Toolkit, Vite, Inter |
| Backend | Python 3.11, FastAPI |
| AI agent | LangGraph |
| LLM | Groq — see *Model selection* below |
| Database | PostgreSQL 16 (SQLAlchemy 2.0) |

---

## The LangGraph workflow

```
START → ingest → extract → validate ─┬─(complete)→ risk_assess → root_cause → capa_recommend → END
                                     └─(empty)─────────────────────────────────────────────── → END
```

| Node | Responsibility |
|---|---|
| `ingest` | Normalise text, detect document kind (email / letter / lab report) |
| `extract` | Structured extraction of all 14 form fields |
| `validate` | Completeness check against the fields a complaint cannot be triaged without |
| `risk_assess` | Risk level, 0–100 score, patient-safety impact, reportability, next actions |
| `root_cause` | Ranked root-cause hypotheses in Ishikawa/6M categories, each with the record that would confirm or exclude it |
| `capa_recommend` | Corrective vs preventive actions, effectiveness check, owner and target |

`root_cause` and `capa_recommend` are proposals for a quality officer to
approve, never conclusions — a root cause is only established by a completed
investigation, and the UI labels them accordingly.

`validate` is a **conditional edge**: if extraction yielded nothing usable the
graph short-circuits to `END` rather than asking the model to risk-assess an
empty complaint.

### Model selection

The assignment specifies Groq `gemma2-9b-it`. **That model has been
decommissioned by Groq** and now returns:

```
400 model_decommissioned: The model `gemma2-9b-it` has been decommissioned
and is no longer supported.
```

The assignment's suggested alternative, `llama-3.3-70b-versatile`, returns
`404 model_not_found` on the API key used here, as do the other Llama and Qwen
models — this key only has access to the `openai/gpt-oss-*` family.

The default is therefore **`openai/gpt-oss-120b`**, which is a Groq-hosted
model and satisfies the "LLMs: utilize Groq" requirement. The model is a single
config value (`GROQ_MODEL` in `.env`), so switching back to `gemma2-9b-it` or
to `llama-3.3-70b-versatile` is a one-line change if either becomes available
on your key.

Verified working on `openai/gpt-oss-120b`: all 14 fields extracted from all
three sample documents, risk assessment returned as parseable JSON, and the
copilot chat answering grounded questions.

### Running without an API key

Every LLM node falls back to a deterministic rule-based extractor
(`app/agent/fallback.py`) when `GROQ_API_KEY` is absent or the model returns
unparseable output. The full workflow therefore runs offline, and the LLM path
can be compared against a reproducible baseline. The response's `used_llm` flag
and the UI's trace line say which path produced the result.

The fallback handles two cases worth noting: negated safety statements
("no adverse events have been reported" must not register as an adverse event),
and keyword scoring across categories rather than first-match-wins, since a
labelling complaint nearly always mentions cartons too.

---

## Running it

**Prerequisites:** Python 3.11+, Node 18+, Docker Desktop running.

### 1. Database

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then paste your Groq key into .env
uvicorn app.main:app --reload --port 8000
```

Get a key at [console.groq.com](https://console.groq.com). Without one the app
still runs, on the rule-based path.

API docs: <http://localhost:8000/docs> · Health: <http://localhost:8000/api/health>

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to port 8000.

> The container publishes Postgres on host port **5433**, not 5432, because a
> locally installed Postgres service commonly occupies 5432.

---

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/intake/upload` | Upload a PDF/DOCX/TXT/EML complaint → runs the graph |
| `POST` | `/api/intake/paste` | Submit pasted complaint text → runs the graph |
| `POST` | `/api/intake/chat` | Ask the AI Copilot about the complaint on screen |
| `POST` | `/api/complaints` | Save the complaint and its risk assessment |
| `GET` | `/api/complaints` | List all complaints |
| `GET` | `/api/complaints/{id}` | Fetch one complaint |
| `GET` | `/api/health` | Status, and whether the LLM path is active |

---

## Bonus features implemented

All six from the assignment's list:

- **Complaint Completeness Checker** — scores the record against the fields
  required for triage and names what is missing, before saving.
- **Duplicate Complaint Detection** — flags existing complaints sharing the
  same batch/lot number, so one defect does not open several investigations.
- **AI Risk Classification** — the `risk_assess` node's level, score and
  reportability call.
- **Complaint Summary** — the `description` field is a model-written factual
  summary rather than the raw document text.
- **Root Cause Recommendation** — ranked hypotheses by Ishikawa/6M category,
  each paired with the record that would confirm or exclude it.
- **CAPA Recommendation** — corrective actions for the affected batch,
  preventive actions for the system, plus an effectiveness check and target.

Plus an **AI Copilot chat** — free-form questions answered against the
extracted complaint only, with an explicit "not in the data" answer rather
than a guess.

---

## Sample documents

`backend/samples/` holds three realistic complaints for the demo:

| File | Scenario | Expected classification |
|---|---|---|
| `complaint_email_contamination.txt` | Black particulate in Paracetamol API | Contamination / Foreign Matter · Critical · risk 90 |
| `complaint_packaging_defect.eml` | Blister seal failure, Metformin 500mg | Packaging Defect · Major · risk 65 |
| `complaint_labelling_error.txt` | Storage-condition artwork mismatch | Labelling Error · Minor · risk 30 |

These are fabricated for demonstration. Company names, batch numbers and
products are invented.

---

## Project layout

```
backend/
  app/
    agent/        LangGraph: state, nodes, graph wiring, rule-based fallback
    routers/      intake (upload/paste/chat) and complaints (save/list)
    services/     Groq client, document parsing
    models.py     Complaint, Attachment, RiskAssessment
  samples/        demo complaint documents
frontend/
  src/
    features/     Redux slices: complaint (the form), intake (the assistant)
    components/   ComplaintForm, IntakePanel, RiskAssessment
    api/          fetch wrapper
```

---

## Known limitations

- **No OCR.** Scanned image-only PDFs are rejected with a clear message;
  the assignment scopes production-grade document parsing out.
- **Extraction progress is staged, not measured.** The backend returns one
  result at the end of the graph run, so the progress bar advances through the
  four node names on a timer rather than reporting real byte progress.
- **No authentication.** Out of scope for the assignment; a real QMS module
  would require audit trails and 21 CFR Part 11 compliant e-signatures.
- **Root-cause and CAPA text is model-generated and unverified.** The model
  will occasionally invent plausible specifics — a part number, an SOP ID —
  that do not exist in your quality system. They are presented as proposals
  for a reviewer precisely because of this; nothing is auto-approved.
- **No migrations yet.** `Base.metadata.create_all` builds the schema on
  startup to keep local setup to one command. Alembic is installed as a
  dependency but not yet wired up; a production deployment would need it.
