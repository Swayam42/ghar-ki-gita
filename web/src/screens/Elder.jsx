import { useEffect, useState } from "react";
import AudioPlayer from "../components/AudioPlayer";
import Recorder from "../components/Recorder";
import { api, setElderToken, uploadBlob } from "../lib/api";
import { deleteLocalRecording, saveLocalRecording } from "../lib/idb";
import { applyPrefs } from "../lib/prefs";

export default function Elder() {
  const [session, setSession] = useState(null);
  const [name, setName] = useState("");
  const [consent, setConsent] = useState(false);
  const [blob, setBlob] = useState(null);
  const [done, setDone] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    document.documentElement.classList.add("landing-mode");
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", "#070707");
    return () => {
      document.documentElement.classList.remove("landing-mode");
      applyPrefs();
    };
  }, []);

  useEffect(() => {
    const token = window.location.hash.replace("#", "");
    if (token) sessionStorage.setItem("gkg_elder_invite", token);
    const invite = sessionStorage.getItem("gkg_elder_invite");
    if (!invite) {
      setError("This link is missing its secret.");
      return;
    }
    api("/elder/session", { method: "POST", body: { token: invite } })
      .then((data) => {
        setElderToken(data.token);
        setSession(data);
      })
      .catch((err) => setError(err.message));
  }, []);

  async function send() {
    if (!blob || !consent || !name) return;
    setSending(true);
    try {
      const created = await api("/elder/answer", {
        method: "POST",
        elder: true,
        body: { speaker_name: name, content_type: blob.type || "audio/webm", consent: true },
      });
      await saveLocalRecording(created.id, blob);
      await uploadBlob(created.upload_url, blob, blob.type);
      await api(`/elder/answer/${created.id}/confirm`, { method: "POST", elder: true });
      await deleteLocalRecording(created.id);
      setDone("Your voice is with the family. They will keep it under this verse.");
    } finally {
      setSending(false);
    }
  }

  return (
    <main className="landing elder-page">
      <nav className="landing-nav">
        <a className="brand" href="/">
          <img src="/mark.svg" alt="" />
          Ghar Ki Gita
        </a>
        <span className="fine">One question</span>
      </nav>

      {error ? (
        <section className="elder-card">
          <p className="kicker">Link</p>
          <h1 className="display display-lg">{error}</h1>
        </section>
      ) : null}

      {!error && !session ? (
        <section className="elder-card">
          <p className="kicker">Opening</p>
          <h1 className="display display-lg">One question from the family</h1>
        </section>
      ) : null}

      {done ? (
        <section className="elder-card">
          <p className="kicker">{session.family_name}</p>
          <h1 className="display display-lg">{done}</h1>
        </section>
      ) : null}

      {session && !done && !error ? (
        <section className="elder-card">
          <p className="kicker">{session.family_name} · {session.chapter}.{session.verse}</p>
          <h1 className="display display-lg">{session.question}</h1>
          <p className="sanskrit">{session.sanskrit}</p>
          <AudioPlayer src={session.question_audio_url} fallbackText={session.question} label="Hear the question" />
          <div className="elder-steps">
            <p className="fine">This page opens one question only. The family can hear and export your recording. Sarvam may write a transcript.</p>
            <label className="field">
              <span>Your name</span>
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Dadi" />
            </label>
            <label className="check">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>I agree to share this recording with the family</span>
            </label>
            <Recorder onReady={setBlob} />
            <button className="btn wide" disabled={!blob || !consent || !name || sending} onClick={send}>
              {sending ? "Sending…" : "Send my voice"}
            </button>
          </div>
        </section>
      ) : null}
    </main>
  );
}
