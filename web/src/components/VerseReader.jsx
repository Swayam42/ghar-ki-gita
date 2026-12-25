import { useEffect, useState } from "react";
import { api, getToken } from "../lib/api";
import AudioPlayer from "./AudioPlayer";

const PANELS = [
  { id: "meaning", label: "Meaning" },
  { id: "life", label: "Real life" },
  { id: "ask", label: "Ask" },
];

export default function VerseReader({ verse, askPanel }) {
  const [audioUrl, setAudioUrl] = useState(verse.audio_url || null);
  const [panel, setPanel] = useState("meaning");
  const [showIast, setShowIast] = useState(false);

  useEffect(() => {
    setAudioUrl(verse.audio_url || null);
    setPanel("meaning");
    setShowIast(false);
  }, [verse.id, verse.audio_url]);

  async function prepareListen() {
    if (audioUrl) return audioUrl;
    if (!getToken() || !verse?.id) return null;
    const started = await api(`/verses/${verse.id}/listen`, { method: "POST" });
    if (started.audio_url) {
      setAudioUrl(started.audio_url);
      return started.audio_url;
    }
    if (!started.audio_pending) return { src: null, fallback: true };
    for (let i = 0; i < 20; i += 1) {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      const fresh = await api(`/verses/${verse.id}`);
      if (fresh.audio_url) {
        setAudioUrl(fresh.audio_url);
        return fresh.audio_url;
      }
      if (!fresh.audio_pending) return { src: null, fallback: true };
    }
    return { src: null, fallback: false };
  }

  return (
    <article className="verse-sheet">
      <button
        type="button"
        className="verse-sanskrit-hit"
        onClick={() => verse.iast && setShowIast((value) => !value)}
        aria-expanded={showIast}
      >
        <p className="sanskrit">{verse.sanskrit}</p>
        {verse.iast ? (
          <span className="fine">{showIast ? "Hide transliteration" : "Show transliteration"}</span>
        ) : null}
      </button>
      {showIast && verse.iast ? <p className="iast">{verse.iast}</p> : null}
      <AudioPlayer
        src={audioUrl}
        fallbackText={`${verse.sanskrit}. ${verse.meaning}`}
        label="Listen to this verse"
        prepareSrc={prepareListen}
        timeline
      />
      <div className="verse-tabs" role="tablist" aria-label="Verse notes">
        {PANELS.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={panel === item.id}
            className={panel === item.id ? "on" : ""}
            onClick={() => setPanel(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>
      {panel === "meaning" ? (
        <div className="meaning-block" role="tabpanel">
          <p className="lede">{verse.meaning}</p>
        </div>
      ) : null}
      {panel === "life" ? (
        <div className="example-block" role="tabpanel">
          {verse.example ? <p className="life-example">{verse.example}</p> : <p className="fine">No real-life note yet.</p>}
        </div>
      ) : null}
      {panel === "ask" ? (
        <div className="ask-block" role="tabpanel">
          {askPanel}
        </div>
      ) : null}
    </article>
  );
}
