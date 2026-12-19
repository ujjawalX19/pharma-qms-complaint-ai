/**
 * The "AI Complaint Intake Assistant" panel: document drop zone, paste
 * fallback, extraction progress, AI Copilot risk assessment and chat.
 */

import { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  STAGES,
  askAssistant,
  pasteText,
  pushUserMessage,
  setProgress,
  setSourceText,
  uploadDocument,
} from "../features/intake/intakeSlice";
import Recommendations from "./Recommendations";
import RiskAssessment from "./RiskAssessment";
import { AlertIcon, DocumentIcon, InfoIcon, SendIcon, SparkIcon, UploadIcon } from "./icons";

const ACCEPT = ".pdf,.docx,.txt,.eml";

export default function IntakePanel() {
  const dispatch = useDispatch();
  const intake = useSelector((s) => s.intake);
  const fileInput = useRef(null);
  const transcriptEnd = useRef(null);

  const [dragging, setDragging] = useState(false);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [pasteValue, setPasteValue] = useState("");
  const [question, setQuestion] = useState("");

  // Advance the staged progress indicator while a request is in flight.
  useEffect(() => {
    if (!intake.loading) return undefined;
    const timers = STAGES.map((stage, i) =>
      setTimeout(() => dispatch(setProgress({ progress: stage.at, label: stage.label })),
        (i + 1) * 600)
    );
    return () => timers.forEach(clearTimeout);
  }, [intake.loading, dispatch]);

  useEffect(() => {
    transcriptEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [intake.messages.length]);

  const handleFile = (file) => {
    if (!file) return;
    dispatch(setSourceText(null));
    dispatch(pushUserMessage(`Uploaded ${file.name}`));
    dispatch(uploadDocument(file));
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const submitPaste = () => {
    const text = pasteValue.trim();
    if (!text) return;
    dispatch(setSourceText(text));
    dispatch(pushUserMessage("Pasted complaint text"));
    dispatch(pasteText(text));
    setPasteOpen(false);
    setPasteValue("");
  };

  const submitQuestion = (e) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || intake.chatPending) return;
    dispatch(pushUserMessage(q));
    dispatch(askAssistant(q));
    setQuestion("");
  };

  return (
    <aside className="panel intake-panel">
      <header className="panel-head">
        <div className="assistant-title">
          <span className="sparkle"><SparkIcon /></span>
          <h2>AI Complaint Intake Assistant</h2>
        </div>
        <span className="beta-chip">BETA</span>
      </header>

      {/* --- drop zone --- */}
      <div
        className={`dropzone${dragging ? " dragging" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileInput.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === "Enter" && fileInput.current?.click()}
      >
        <span className="upload-icon"><UploadIcon /></span>
        <p>
          Drag &amp; drop complaint document here
          <br />
          or <span className="link">click to browse</span>
        </p>
        <input
          ref={fileInput}
          type="file"
          accept={ACCEPT}
          hidden
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      <div className="or-divider"><span>OR</span></div>

      {!pasteOpen ? (
        <button type="button" className="paste-btn" onClick={() => setPasteOpen(true)}>
          <DocumentIcon /> Paste Complaint Text / Email
        </button>
      ) : (
        <div className="paste-area">
          <textarea
            rows={7}
            autoFocus
            placeholder="Paste the complaint email or letter here..."
            value={pasteValue}
            onChange={(e) => setPasteValue(e.target.value)}
          />
          <div className="paste-actions">
            <button type="button" className="btn btn-ghost" onClick={() => setPasteOpen(false)}>
              Cancel
            </button>
            <button type="button" className="btn btn-primary" onClick={submitPaste}>
              Extract
            </button>
          </div>
        </div>
      )}

      <div className="formats-note">
        <InfoIcon />
        <div>
          Supported formats: PDF, DOCX, TXT, EML
          <br />
          Max file size: 10MB
        </div>
      </div>

      {/* --- extraction progress --- */}
      {(intake.loading || intake.progress > 0) && (
        <div className="progress-block">
          <h3 className="mini-title">Extraction Progress</h3>
          <div className="progress-row">
            <div className="track">
              <div className="fill" style={{ width: `${intake.progress}%` }} />
            </div>
            <span className="pct">{intake.progress}%</span>
          </div>
          <p className="stage">{intake.stageLabel}</p>
          {intake.trace.length > 0 && (
            <p className="trace">
              LangGraph: {intake.trace.join(" \u2192 ")}
              {" \u00b7 "}
              {intake.modelUsed}
            </p>
          )}
        </div>
      )}

      {/* --- completeness + duplicates (bonus features) --- */}
      {intake.progress === 100 && (
        <div className="insights">
          <div className="insight">
            <span className="insight-label">Completeness</span>
            <span className="insight-value">{intake.completenessScore}%</span>
          </div>
          {intake.missingFields.length > 0 && (
            <p className="insight-note warn">
              <AlertIcon />
              <span>Missing: {intake.missingFields.join(", ")}</span>
            </p>
          )}
          {intake.duplicateOf.length > 0 && (
            <p className="insight-note warn">
              <AlertIcon />
              <span>
                Possible duplicate of {intake.duplicateOf.join(", ")} (same batch).
              </span>
            </p>
          )}
        </div>
      )}

      <RiskAssessment risk={intake.risk} />
      <Recommendations rootCauses={intake.rootCauses} capa={intake.capa} />

      {/* --- chat --- */}
      <h3 className="mini-title">AI Assistant</h3>
      <div className="transcript">
        {intake.messages.map((m, i) => (
          <div className={`bubble ${m.role}`} key={i}>
            {m.role === "assistant" && <span className="bot">AI</span>}
            <p>{m.text}</p>
          </div>
        ))}
        {intake.chatPending && (
          <div className="bubble assistant">
            <span className="bot">AI</span>
            <p className="thinking">Thinking...</p>
          </div>
        )}
        <div ref={transcriptEnd} />
      </div>

      <form className="ask-row" onSubmit={submitQuestion}>
        <input
          type="text"
          placeholder="Ask me anything about this complaint..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button type="submit" className="send-btn" aria-label="Send" disabled={intake.chatPending}>
          <SendIcon />
        </button>
      </form>
      <p className="disclaimer">AI responses may contain errors. Please verify information.</p>
    </aside>
  );
}
