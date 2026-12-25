import { useEffect, useRef, useState } from "react";
import { startRecording } from "../lib/recorder";

export default function Recorder({ onReady, maxMs = 300000 }) {
  const session = useRef(null);
  const timer = useRef(null);
  const [live, setLive] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [blob, setBlob] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => () => {
    clearInterval(timer.current);
    session.current?.stop();
  }, []);

  async function toggle() {
    setError("");
    if (!live) {
      try {
        session.current = await startRecording();
        setLive(true);
        setBlob(null);
        setSeconds(0);
        timer.current = setInterval(() => {
          setSeconds((n) => {
            if ((n + 1) * 1000 >= maxMs) toggleStop();
            return n + 1;
          });
        }, 1000);
      } catch {
        setError("Microphone access is needed to keep this voice.");
      }
    } else {
      await toggleStop();
    }
  }

  async function toggleStop() {
    clearInterval(timer.current);
    const recorded = await session.current?.stop();
    setLive(false);
    if (recorded) {
      setBlob(recorded);
      onReady?.(recorded);
    }
  }

  return (
    <div className="recorder">
      <button type="button" className={`rec-btn ${live ? "hot" : ""}`} onClick={toggle}>
        {live ? "Stop" : "Record"}
      </button>
      <div className="kicker">{live ? `Recording ${seconds}s` : blob ? "Listen back, then send" : "Tap to speak"}</div>
      <p className="fine">Keep it under 5 minutes. The original recording is saved.</p>
      {blob ? <audio controls src={URL.createObjectURL(blob)} /> : null}
      {error ? <p className="fine">{error}</p> : null}
    </div>
  );
}
