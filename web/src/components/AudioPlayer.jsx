import { useRef, useState } from "react";
import { speakFallback } from "../lib/recorder";
import { IconPause, IconPlay } from "./Icons";

export default function AudioPlayer({ src, fallbackText, label = "Listen", prepareSrc }) {
  const audioRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [readySrc, setReadySrc] = useState(src || null);

  async function toggle() {
    let playSrc = readySrc || src;
    if (!playSrc && prepareSrc) {
      playSrc = await prepareSrc();
      if (playSrc) setReadySrc(playSrc);
    }
    if (!playSrc) {
      speakFallback(fallbackText || "");
      setPlaying(true);
      setTimeout(() => setPlaying(false), 1800);
      return;
    }
    const audio = audioRef.current;
    if (!audio) return;
    if (playing) {
      audio.pause();
      setPlaying(false);
    } else {
      if (audio.src !== playSrc) audio.src = playSrc;
      await audio.play();
      setPlaying(true);
    }
  }

  const playSrc = readySrc || src;

  return (
    <div className="player">
      <button type="button" onClick={toggle} aria-label={playing ? "Pause" : label}>
        {playing ? <IconPause /> : <IconPlay />}
      </button>
      <div>
        <strong>{label}</strong>
        <div className="fine">{playSrc ? "Tap to hear the verse" : "Spoken on this phone"}</div>
      </div>
      {playSrc ? <audio ref={audioRef} src={playSrc} onEnded={() => setPlaying(false)} preload="none" /> : <audio ref={audioRef} onEnded={() => setPlaying(false)} preload="none" />}
    </div>
  );
}
