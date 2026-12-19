/**
 * Thin fetch wrapper around the FastAPI backend.
 *
 * Vite proxies /api -> http://localhost:8000 (see vite.config.js), so the
 * browser makes same-origin requests in development.
 */

async function handle(response) {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* response had no JSON body - keep the status message */
    }
    throw new Error(detail);
  }
  return response.json();
}

export const api = {
  /** POST a complaint document (PDF / DOCX / TXT / EML) for AI extraction. */
  uploadDocument(file) {
    const form = new FormData();
    form.append("file", file);
    return fetch("/api/intake/upload", { method: "POST", body: form }).then(handle);
  },

  /** POST raw pasted complaint text / email for AI extraction. */
  pasteText(text) {
    return fetch("/api/intake/paste", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    }).then(handle);
  },

  /** Ask the AI Copilot a question about the complaint currently on screen. */
  chat({ question, contextText, fields }) {
    return fetch("/api/intake/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, context_text: contextText, fields }),
    }).then(handle);
  },

  /** Persist the complaint shown in the form. */
  saveComplaint(payload) {
    return fetch("/api/complaints", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(handle);
  },

  listComplaints() {
    return fetch("/api/complaints").then(handle);
  },
};
