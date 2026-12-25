import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AudioPlayer from "../components/AudioPlayer";
import Recorder from "../components/Recorder";
import { PageSkeleton } from "../components/Skeleton";
import { api, uploadBlob } from "../lib/api";
import { deleteLocalRecording, saveLocalRecording } from "../lib/idb";

export default function Family() {
  const [families, setFamilies] = useState(null);
  const [family, setFamily] = useState(null);
  const [memories, setMemories] = useState([]);
  const [name, setName] = useState("Sharma Parivar");
  const [joinCode, setJoinCode] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const [copied, setCopied] = useState("");
  const [activeQuestion, setActiveQuestion] = useState(null);
  const [blob, setBlob] = useState(null);
  const [consent, setConsent] = useState(false);
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");
  const [joinError, setJoinError] = useState("");
  const [saving, setSaving] = useState(false);

  async function refresh() {
    const profile = await api("/me");
    setMe(profile);
    const list = await api("/families");
    setFamilies(list);
    const current = list.find((item) => item.status === "active") || list[0];
    if (!current) {
      setFamily(null);
      setMemories([]);
      return;
    }
    if (current.status !== "active") {
      setFamily(current);
      return;
    }
    const detail = await api(`/families/${current.id}`);
    setFamily(detail);
    setMemories(await api(`/families/${current.id}/memories`));
  }

  useEffect(() => { refresh().catch((err) => setError(err.message)); }, []);

  async function createFamily(event) {
    event.preventDefault();
    await api("/families", { method: "POST", body: { name } });
    await refresh();
  }

  async function askToJoin(event) {
    event.preventDefault();
    setJoinError("");
    try {
      await api("/join", { method: "POST", body: { code: joinCode.trim() } });
      await refresh();
    } catch (err) {
      setJoinError(err.message);
    }
  }

  async function copyCode() {
    if (!family?.join_code) return;
    await navigator.clipboard.writeText(family.join_code).catch(() => {});
    setCopied("Family code copied. Share it only with people you want in this house.");
  }

  async function rotateCode() {
    const data = await api(`/families/${family.id}/join-code`, { method: "POST" });
    setFamily({ ...family, join_code: data.join_code });
    setCopied("New family code is ready. The old code no longer works.");
  }

  async function makeInvite() {
    const invite = await api(`/families/${family.id}/invites`, { method: "POST", body: { kind: "member" } });
    const url = `${window.location.origin}${invite.path}`;
    setInviteUrl(url);
    await navigator.clipboard.writeText(url).catch(() => {});
  }

  async function sendAnswer() {
    if (!blob || !consent || !activeQuestion) return;
    setSaving(true);
    try {
      const created = await api(`/families/${family.id}/answers`, {
        method: "POST",
        body: {
          question_id: activeQuestion.id,
          speaker_name: me.profile.display_name,
          content_type: blob.type || "audio/webm",
          consent: true,
        },
      });
      await saveLocalRecording(created.id, blob);
      await uploadBlob(created.upload_url, blob, blob.type);
      await api(`/families/${family.id}/answers/${created.id}/confirm`, { method: "POST" });
      await deleteLocalRecording(created.id);
      setBlob(null);
      setActiveQuestion(null);
      setConsent(false);
      await refresh();
    } finally {
      setSaving(false);
    }
  }

  if (error) return <p>{error}</p>;
  if (!families) return <PageSkeleton />;

  if (!families.length) {
    return (
      <section className="stack">
        <p className="kicker">Private house</p>
        <h1 className="display display-lg">Start or join a family</h1>
        <p className="lede">Create a room, or enter the short code the keeper shared with you.</p>
        <form className="card stack" onSubmit={createFamily}>
          <p className="kicker">Create</p>
          <label className="field">
            <span>Family name</span>
            <input value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <button className="btn saffron wide" type="submit">Create family</button>
        </form>
        <form className="card stack" onSubmit={askToJoin}>
          <p className="kicker">Join</p>
          <label className="field">
            <span>Family code</span>
            <input
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
              placeholder="ABCD-EFGH"
              autoCapitalize="characters"
              autoCorrect="off"
              spellCheck="false"
            />
          </label>
          {joinError ? <p className="fine">{joinError}</p> : null}
          <button className="btn wide" type="submit">Ask to join</button>
        </form>
      </section>
    );
  }

  if (family && family.status === "pending") {
    return (
      <div className="pending">
        <div className="stack">
          <p className="kicker">Almost inside</p>
          <h1 className="display display-lg">Waiting for the keeper</h1>
          <p className="lede">You will see memories after {family.family_name || family.name} approves you.</p>
        </div>
      </div>
    );
  }

  return (
    <section className="stack">
      <div>
        <p className="kicker">Family</p>
        <h1 className="display display-lg">{family?.name}</h1>
      </div>

      <Link className="btn saffron wide" to="/chapters">Ask about a verse</Link>

      {family?.role === "keeper" ? (
        <div className="card stack">
          <p className="kicker">Family code</p>
          <p className="family-code">{family.join_code}</p>
          <p className="fine">Share this code with family. They can ask to join. You approve each person before they hear anything.</p>
          <button className="btn wide" type="button" onClick={copyCode}>Copy family code</button>
          <button className="btn ghost wide" type="button" onClick={rotateCode}>Make a new code</button>
          {copied ? <p className="notice">{copied}</p> : null}
          <button className="btn ghost wide" type="button" onClick={makeInvite}>Copy invite link</button>
          {inviteUrl ? <p className="notice">Invite copied. The name in the link is decoration. The secret is after #.</p> : null}
          {family.members?.map((member) => (
            <div className="row" key={member.user_id} style={{ justifyContent: "space-between" }}>
              <div className="row">
                <div className="avatar">{member.display_name.slice(0, 1)}</div>
                <div>
                  <strong>{member.display_name}</strong>
                  <div className="fine">{member.role} · {member.status}</div>
                </div>
              </div>
              {member.status === "pending" ? (
                <button className="btn ghost" onClick={async () => {
                  await api(`/families/${family.id}/members/${member.user_id}`, { method: "POST" });
                  await refresh();
                }}>Approve</button>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}

      {!memories.length ? (
        <div className="empty">
          <p className="kicker">Memories</p>
          <p className="lede" style={{ marginTop: 8 }}>No voices yet. Open a verse and ask how the family has lived it.</p>
        </div>
      ) : memories.map((question) => (
        <article className="stack" key={question.id}>
          <div className="meta-line">
            <span>{question.chapter}.{question.verse}</span>
            <span>{question.asked_by_name}</span>
          </div>
          <p className="lede">{question.body}</p>
          {question.answers.map((answer) => (
            <div className="memory-card" key={answer.id}>
              <div className="row">
                <div className="avatar">{answer.speaker_name.slice(0, 1)}</div>
                <div>
                  <strong>{answer.speaker_name}</strong>
                  <div className="fine">{answer.status.replace("_", " ")}</div>
                </div>
              </div>
              {answer.audio_url ? <AudioPlayer src={answer.audio_url} label={`Play ${answer.speaker_name}`} /> : null}
              {answer.transcript ? <p>{answer.transcript}</p> : <p className="fine">The voice is saved. Transcript is still being written.</p>}
              {answer.translation ? <p className="fine">{answer.translation}</p> : null}
              {family.role === "keeper" && answer.status === "pending_review" ? (
                <button className="btn saffron" onClick={async () => {
                  await api(`/families/${family.id}/answers/${answer.id}/approve`, { method: "POST" });
                  await refresh();
                }}>Approve this voice</button>
              ) : null}
            </div>
          ))}
          <button className="btn ghost" onClick={() => setActiveQuestion(question)}>Answer in your voice</button>
        </article>
      ))}

      {activeQuestion ? (
        <div className="card stack">
          <p className="kicker">Your answer</p>
          <p>{activeQuestion.body}</p>
          <p className="fine">The family can hear and export this recording. Sarvam may process the audio to make a transcript.</p>
          <label className="check">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            <span>I agree</span>
          </label>
          <Recorder onReady={setBlob} />
          <button className="btn saffron wide" disabled={!blob || !consent || saving} onClick={sendAnswer}>
            {saving ? "Saving…" : "Save this voice"}
          </button>
        </div>
      ) : null}
    </section>
  );
}
