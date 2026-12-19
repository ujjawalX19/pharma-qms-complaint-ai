/**
 * Redux slice for the "AI Complaint Intake Assistant" panel.
 *
 * Owns the upload/paste lifecycle, the extraction progress indicator, the
 * AI Copilot risk assessment and the assistant chat transcript.
 */

import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { api } from "../../api/client";
import { applyExtraction } from "../complaint/complaintSlice";

/**
 * The backend returns one result at the end of the LangGraph run, so there is
 * no real byte-level progress to report. These stages mirror the graph's
 * nodes (ingest -> extract -> validate -> risk_assess) and advance on a timer
 * so the operator can see which step is running.
 */
export const STAGES = [
  { at: 10, label: "Reading document content..." },
  { at: 35, label: "Extracting complaint fields..." },
  { at: 65, label: "Validating completeness against QMS requirements..." },
  { at: 70, label: "Running AI Copilot risk assessment..." },
  { at: 88, label: "Proposing root causes and CAPA..." },
];

const initialState = {
  loading: false,
  progress: 0,
  stageLabel: "",
  sourceFilename: null,
  sourceText: null,
  documentKind: null,
  usedLlm: false,
  modelUsed: null,
  trace: [],
  risk: null,
  rootCauses: [],
  capa: null,
  completenessScore: 0,
  missingFields: [],
  duplicateOf: [],
  error: null,
  messages: [
    {
      role: "assistant",
      text:
        "Upload a complaint document or paste text above. " +
        "I will automatically extract the details and populate the form for you.",
    },
  ],
  chatPending: false,
};

/** Shared post-processing for both intake routes. */
async function runIntake(call, { dispatch, rejectWithValue }) {
  try {
    const result = await call();
    dispatch(applyExtraction(result.fields));
    return result;
  } catch (err) {
    return rejectWithValue(err.message);
  }
}

export const uploadDocument = createAsyncThunk(
  "intake/upload",
  (file, thunkApi) => runIntake(() => api.uploadDocument(file), thunkApi)
);

export const pasteText = createAsyncThunk(
  "intake/paste",
  (text, thunkApi) => runIntake(() => api.pasteText(text), thunkApi)
);

export const askAssistant = createAsyncThunk(
  "intake/chat",
  async (question, { getState, rejectWithValue }) => {
    const { complaint, intake } = getState();
    try {
      const res = await api.chat({
        question,
        contextText: intake.sourceText,
        fields: complaint.fields,
      });
      return res.answer;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

/** Shared reducer for a finished upload/paste. */
function intakeFulfilled(state, action) {
  const r = action.payload;
  state.loading = false;
  state.progress = 100;
  state.stageLabel = "Extraction complete.";
  state.documentKind = r.document_kind;
  state.sourceFilename = r.source_filename;
  state.usedLlm = r.used_llm;
  state.modelUsed = r.model_used || (r.used_llm ? "LLM" : "rule-based fallback");
  state.trace = r.trace || [];
  state.risk = r.risk || null;
  state.rootCauses = r.root_causes || [];
  state.capa = r.capa || null;
  state.completenessScore = r.completeness_score ?? 0;
  state.missingFields = r.missing_fields || [];
  state.duplicateOf = r.duplicate_of || [];

  const filledCount = Object.values(r.fields || {}).filter(
    (v) => v !== null && v !== undefined && v !== ""
  ).length;

  let summary = `Extracted ${filledCount} fields from ${
    r.source_filename || "the pasted text"
  } and populated the form.`;
  if (r.missing_fields?.length) {
    summary += ` Still missing: ${r.missing_fields.join(", ")}.`;
  }
  if (r.duplicate_of?.length) {
    summary += ` Possible duplicate of ${r.duplicate_of.join(", ")} (same batch).`;
  }
  if (!r.used_llm) {
    summary +=
      " (Rule-based extraction - add GROQ_API_KEY to backend/.env for LLM extraction.)";
  }
  state.messages.push({ role: "assistant", text: summary });
}

function intakePending(state) {
  state.loading = true;
  state.progress = 5;
  state.stageLabel = STAGES[0].label;
  state.error = null;
  state.risk = null;
  state.rootCauses = [];
  state.capa = null;
  state.duplicateOf = [];
}

function intakeRejected(state, action) {
  state.loading = false;
  state.progress = 0;
  state.stageLabel = "";
  state.error = action.payload || "Extraction failed.";
  state.messages.push({
    role: "assistant",
    text: `I could not process that document: ${state.error}`,
  });
}

const intakeSlice = createSlice({
  name: "intake",
  initialState,
  reducers: {
    setProgress(state, action) {
      // Never let the simulated ticker overtake the real completion.
      if (state.loading) {
        state.progress = action.payload.progress;
        state.stageLabel = action.payload.label;
      }
    },
    setSourceText(state, action) {
      state.sourceText = action.payload;
    },
    pushUserMessage(state, action) {
      state.messages.push({ role: "user", text: action.payload });
    },
    resetIntake() {
      return { ...initialState, messages: initialState.messages };
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(uploadDocument.pending, intakePending)
      .addCase(uploadDocument.fulfilled, intakeFulfilled)
      .addCase(uploadDocument.rejected, intakeRejected)
      .addCase(pasteText.pending, intakePending)
      .addCase(pasteText.fulfilled, intakeFulfilled)
      .addCase(pasteText.rejected, intakeRejected)
      .addCase(askAssistant.pending, (state) => {
        state.chatPending = true;
      })
      .addCase(askAssistant.fulfilled, (state, action) => {
        state.chatPending = false;
        state.messages.push({ role: "assistant", text: action.payload });
      })
      .addCase(askAssistant.rejected, (state, action) => {
        state.chatPending = false;
        state.messages.push({
          role: "assistant",
          text: action.payload || "I could not answer that.",
        });
      });
  },
});

export const { setProgress, setSourceText, pushUserMessage, resetIntake } =
  intakeSlice.actions;
export default intakeSlice.reducer;
