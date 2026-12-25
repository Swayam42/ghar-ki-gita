import { useEffect, useState } from "react";
import { api, getToken } from "../lib/api";
import AudioPlayer from "./AudioPlayer";

export default function VerseReader({ verse }) {
  const [audioUrl, setAudioUrl] = useState(verse.audio_url || null);

  useEffect(() => {
    setAudioUrl(verse.audio_url || null);
  }, [verse.id, verse.audio_url]);

  async function prepareListen() {
    if (audioUrl) return audioUrl;
    if (!getToken() || !verse?.id) return null;
    const started = await api(`/verses/${verse.id}/listen`, { method: "POST" });
    if (started.audio_url) {
      setAudioUrl(started.audio_url);
      return started.audio_url;
    }
    if (!started.audio_pending) return null;
    for (let i = 0; i < 12; i += 1) {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      const fresh = await api(`/verses/${verse.id}`);
      if (fresh.audio_url) {
        setAudioUrl(fresh.audio_url);
        return fresh.audio_url;
      }
      if (!fresh.audio_pending) return null;
    }
    return null;
  }

  return (
    <article className="verse-sheet">
      <div className="meta-line">
        <span>{verse.chapter_name || `Chapter ${verse.chapter}`}</span>
        <span>{verse.chapter}.{verse.verse}</span>
      </div>
      <p className="sanskrit">{verse.sanskrit}</p>
      {verse.iast ? <p className="iast">{verse.iast}</p> : null}
      <AudioPlayer
        src={audioUrl}
        fallbackText={`${verse.sanskrit}. ${verse.meaning}`}
        label="Listen to this verse"
        prepareSrc={prepareListen}
      />
      <div className="meaning-block">
        <p className="kicker">Meaning</p>
        <p className="lede">{verse.meaning}</p>
      </div>
      {verse.example ? (
        <div className="example-block">
          <p className="kicker">Everyday</p>
          <p>{verse.example}</p>
        </div>
      ) : null}
    </article>
  );
}
