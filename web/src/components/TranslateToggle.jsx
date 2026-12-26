import { useState } from "react";
import { api } from "../lib/api";

export default function TranslateToggle({ familyId, answer, language }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState(answer.translation || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const transcript = answer.transcript;
  if (!transcript) return null;

  const same = text && text.trim() === transcript.trim();
  const label = language === "hi" ? "हिन्दी" : "English";

  async function toggle() {
    if (open) {
      setOpen(false);
      return;
    }
    if (text) {
      setOpen(true);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await api(`/families/${familyId}/answers/${answer.id}/translate`, { method: "POST" });
      setText(data.translation || "");
      setOpen(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="voice-copy">
      <p>{open && text ? text : transcript}</p>
      {same ? null : (
        <button
          type="button"
          className={`translate-icon ${open ? "on" : ""}`}
          onClick={toggle}
          disabled={busy}
          aria-pressed={open}
          aria-label={open ? "Show original transcript" : `Translate to ${label}`}
          title={open ? "Original" : label}
        >
          <span>अ</span>
          <span>A</span>
        </button>
      )}
      {error ? <p className="fine">{error}</p> : null}
    </div>
  );
}
