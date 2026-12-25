import { useEffect, useRef, useState } from "react";
import { speakFallback } from "../lib/recorder";
import { IconPause, IconPlay } from "./Icons";

function clock(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
  const whole = Math.floor(seconds);
  const minutes = Math.floor(whole / 60);
  const rest = String(whole % 60).padStart(2, "0");
  return `${minutes}:${rest}`;
}

export default function AudioPlayer({
  src,
  fallbackText,
  label = "Listen",
  prepareSrc,
  timeline = false,
}) {
  const audioRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [busy, setBusy] = useState(false);
  const [readySrc, setReadySrc] = useState(src || null);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    setReadySrc(src || null);
    setPlaying(false);
    setTime(0);
    setDuration(0);
  }, [src]);

  async function toggle() {
    if (busy) return;
    let playSrc = readySrc || src;
    if (!playSrc && prepareSrc) {
      setBusy(true);
      try {
        const prepared = await prepareSrc();
        if (prepared && typeof prepared === "object") {
          playSrc = prepared.src || null;
          if (!playSrc && prepared.fallback === false) return;
        } else {
          playSrc = prepared;
        }
        if (playSrc) setReadySrc(playSrc);
      } finally {
        setBusy(false);
      }
    }
    if (!playSrc) {
      speakFallback(fallbackText || "");
      setPlaying(true);
      setTimeout(() => setPlaying(false), 1800);
      return;
    }
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.src !== playSrc) audio.src = playSrc;
    if (!audio.paused && !audio.ended) {
      audio.pause();
      return;
    }
    try {
      await audio.play();
    } catch {
      setPlaying(false);
    }
  }

  function seek(event) {
    const audio = audioRef.current;
    const next = Number(event.target.value);
    if (!audio || !Number.isFinite(next)) return;
    audio.currentTime = next;
    setTime(next);
  }

  const playSrc = readySrc || src;
  const status = busy ? "Preparing the voice" : playSrc ? "Saved on this verse" : "Spoken on this phone";

  return (
    <div className={timeline ? "player player-line" : "player"}>
      <button
        type="button"
        onClick={toggle}
        disabled={busy}
        aria-label={playing ? "Pause" : label}
      >
        {playing ? <IconPause /> : <IconPlay />}
      </button>
      {timeline ? (
        <div className="player-track">
          <input
            type="range"
            min="0"
            max={duration || 0}
            step="0.1"
            value={Math.min(time, duration || 0)}
            onChange={seek}
            disabled={!playSrc || !duration}
            aria-label="Verse timeline"
            aria-valuemin={0}
            aria-valuemax={Math.round(duration || 0)}
            aria-valuenow={Math.round(time)}
          />
          <div className="player-meta">
            <span>{busy ? status : label}</span>
            <span>{clock(time)} / {clock(duration)}</span>
          </div>
        </div>
      ) : (
        <div>
          <strong>{label}</strong>
          <div className="fine">{status}</div>
        </div>
      )}
      <audio
        ref={audioRef}
        src={playSrc || undefined}
        preload="metadata"
        onTimeUpdate={(event) => setTime(event.currentTarget.currentTime || 0)}
        onLoadedMetadata={(event) => setDuration(event.currentTarget.duration || 0)}
        onDurationChange={(event) => setDuration(event.currentTarget.duration || 0)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
      />
    </div>
  );
}
