# Demo video scripts

AIVOA asks for **two** videos, 5–10 minutes each. Record them yourself — the
interview assumes you can explain and extend this code.

Before recording:

```bash
docker compose up -d
cd backend  && .venv/Scripts/activate && uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

Reset the database first so numbering starts at `CC-YYYY-0001`:

```bash
docker compose down -v && docker compose up -d
```

Record at 1080p. Screen + microphone. Zoom the editor to ~16pt so code is
readable at YouTube/Drive compression.

---

## Video 1 — Working demonstration (~6 min)

### Say this about the model, in video 2

> "The brief specifies `gemma2-9b-it`. Groq has decommissioned that model — the
> API returns `model_decommissioned`. The suggested alternative
> `llama-3.3-70b-versatile` returns a 404 on my key, so I probed what the key
> could actually reach and settled on `openai/gpt-oss-120b`, still on Groq.
> It's one config value, so it swaps back in a line."

Show the real 400 and 404 responses on screen — that's stronger than saying it.

### 0:00–0:40 · Frame the problem

> "Under GMP, every customer complaint about a marketed batch has to be
> recorded, investigated and trended. The bottleneck is intake — complaints
> arrive as unstructured emails and letters, and someone retypes them into the
> QMS. Fields get missed, severity is judged inconsistently, and two reports
> about the same batch become two investigations. This system automates the
> intake step and leaves the judgement with the reviewer."

Show the empty two-panel screen: the Log Customer Complaint form with every
field at "Awaiting AI extraction…", and the AI Complaint Intake Assistant.

### 0:40–2:15 · Upload path — the critical complaint

Drag `backend/samples/complaint_email_contamination.txt` onto the drop zone.

Narrate while the progress bar advances:

> "The progress indicator is tracking the four LangGraph nodes — ingest,
> extract, validate, risk_assess. The trace line underneath names the model
> that actually ran, so a fallback is visible rather than hidden."

When the form populates, call out:
- All 14 fields filled; AI-filled fields carry a blue left edge
- Batch `PCM-2411-073`, 125 kg, dates normalised to the date inputs
- Complaint Type → **Contamination / Foreign Matter**, Severity → **Critical**
- Completeness **100%**
- Risk card: **Critical, 90/100**, regulatory reportable **Yes**, six actions

> "The risk assessment is a recommendation, not a decision. Every field stays
> editable — the quality officer owns the record."

Click **Save Complaint** → point at `CC-2026-0001`.

### 2:15–3:30 · Duplicate detection

Upload the same file again.

> "Same batch number. The system flags it against CC-2026-0001 before a second
> investigation gets opened — that's the Duplicate Complaint Detection bonus
> feature."

### 3:30–4:45 · Paste path + the two other categories

Click **Paste Complaint Text / Email**, paste
`complaint_packaging_defect.eml`, press Extract.

> "Different document shape, same graph."

Point out it comes back **Packaging Defect / Major / risk 65**, and explain:

> "This one is worth a second look. The email says 'no patient complaints or
> adverse events have been reported'. A naive keyword matcher sees the word
> 'adverse' and escalates this to Critical — mine did, on the first run. The
> extractor now strips sentences that explicitly deny a safety event, so it
> correctly lands on Major."

Then `complaint_labelling_error.txt` → **Labelling Error / Minor / risk 30**.

> "Same bug class here: this document says 'carton' twice, so first-match-wins
> typed it as a Packaging Defect. I replaced that with keyword scoring across
> all categories."

### 4:45–5:30 · Completeness checker

Paste two lines only — e.g. `Customer Name: Acme Pharma` and a sentence of
description — and extract.

> "Completeness drops and the assistant names exactly which triage-critical
> fields are missing, before anything is saved."

### 5:30–6:00 · Persistence

```bash
docker exec aivoa-postgres psql -U aivoa -d aivoa_complaints \
  -c "SELECT complaint_number, batch_number, complaint_type, initial_severity FROM complaints;"
```

> "Postgres, with the risk assessment in a linked table."

---

## Video 2 — Code walkthrough (~8 min)

AIVOA asks specifically for the end-to-end path: **frontend input → frontend
code → API endpoint → backend processing → LangGraph → response populating the
form and the risk assessment.** Follow that order exactly.

### 0:00–0:30 · Map

> "One request, start to finish: a dropped file in the React panel, through
> the FastAPI endpoint, into the LangGraph agent, and back onto the form."

Show the folder tree.

### 0:30–2:00 · Frontend input and state

`src/components/IntakePanel.jsx`
- `handleDrop` → `handleFile` → dispatches the `uploadDocument` thunk
- The staged progress `useEffect`, and say plainly it is **indicative, not
  measured** — the backend returns one result at the end of the graph run

`src/features/intake/intakeSlice.js`
- `uploadDocument` is a `createAsyncThunk` calling `api.uploadDocument`
- `runIntake` dispatches `applyExtraction(result.fields)` **into the other
  slice** — this is the line that makes the form populate
- `intakeFulfilled` stores risk, completeness, duplicates, trace

`src/features/complaint/complaintSlice.js`
- `applyExtraction` writes each non-empty field and records `aiFilled`
- `setField` removes a field from `aiFilled` once a human edits it

> "Two slices because they have two owners: the assistant owns the extraction
> lifecycle, the form owns the record being edited."

### 2:00–2:45 · The API call

`src/api/client.js` — `FormData` POST to `/api/intake/upload`; Vite proxies
`/api` to port 8000 (`vite.config.js`).

### 2:45–4:00 · Endpoint and parsing

`app/routers/intake.py` → `upload_document`
- 10 MB guard, extension dispatch, explicit 415/422 rather than a 500
- `extract_text` in `app/services/parsing.py` — pdfplumber / python-docx /
  email / plain text
- then `run_intake(text, filename, "upload")`

### 4:00–6:15 · The LangGraph agent — spend the most time here

`app/agent/graph.py`

> "StateGraph over a typed ComplaintState. ingest → extract → validate, then a
> **conditional edge**: if extraction produced nothing usable we go straight to
> END instead of asking the model to risk-assess an empty complaint."

`app/agent/state.py` — the shared TypedDict; each node returns only the keys it
changes.

`app/agent/nodes.py`
- `extract`: the system prompt pins the 14 keys, the enum values, `YYYY-MM-DD`
  dates, and "use null, never invent". Walk through the **merge** — the model's
  answer wins, rule-based fills its nulls
- `validate`: `REQUIRED_FIELDS` → completeness score
- `risk_assess`: separate prompt, conservative instruction, normalises
  `recommended_actions` whether the model returns a list or a string

`app/services/llm.py`
- `_first_json_object` — a brace-balancing scan that ignores braces inside
  strings, because models wrap JSON in prose and fences
- every failure path returns `None` so the graph never dies on a model error

`app/agent/fallback.py`

> "This is the part I'd defend hardest. Without a key the whole workflow still
> runs, and I get a reproducible baseline to compare the LLM against."

Show `_strip_negated_safety` and the scoring `_classify`, and tie them back to
the two bugs demonstrated in video 1.

### 6:15–7:15 · Back to the form

`app/routers/complaints.py` → `create_complaint`
- `_parse_date` across six formats, `_coerce_enum` matching strings to enums
- `RiskAssessment` written as a related row

Then the round trip: response → `applyExtraction` → `ComplaintForm.jsx` renders
`SECTIONS`, blue edge on `ai-filled`, `RiskAssessment.jsx` renders the card.

### 7:15–8:00 · Limitations, honestly

> "No OCR — scanned image-only PDFs are rejected with a clear message rather
> than silently returning nothing. The progress bar is staged, not measured. No
> auth or audit trail; a real QMS module needs 21 CFR Part 11 e-signatures.
> Alembic is a dependency but migrations aren't wired yet — the schema is built
> on startup."

---

## Things not to say

- Don't claim the progress bar reflects real backend progress.
- Don't claim OCR works.
- Don't present the sample complaints as real — say they're fabricated.
- Don't read these scripts aloud verbatim. Rephrase in your own words; the
  interview will test whether the understanding is yours.
