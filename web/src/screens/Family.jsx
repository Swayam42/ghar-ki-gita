import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PeopleRail from "../components/PeopleRail";
import Recorder from "../components/Recorder";
import VerseFolders from "../components/VerseFolders";
import { PageSkeleton } from "../components/Skeleton";
import { api, uploadBlob } from "../lib/api";
import { pickFamily, rememberFamily } from "../lib/family";
import { deleteLocalRecording, saveLocalRecording } from "../lib/idb";
import { makeJoinQr, shareJoinLink } from "../lib/invite";

export default function Family() {
  const [families, setFamilies] = useState(null);
  const [family, setFamily] = useState(null);
  const [memories, setMemories] = useState([]);
  const [name, setName] = useState("Sharma Parivar");
  const [joinCode, setJoinCode] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const [qrUrl, setQrUrl] = useState("");
  const [showCode, setShowCode] = useState(false);
  const [showJoinCode, setShowJoinCode] = useState(false);
  const [copied, setCopied] = useState("");
  const [activeQuestion, setActiveQuestion] = useState(null);
  const [blob, setBlob] = useState(null);
  const [consent, setConsent] = useState(false);
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");
  const [joinError, setJoinError] = useState("");
  const [saving, setSaving] = useState(false);
  const [verse, setVerse] = useState(null);
  const [inviteMode, setInviteMode] = useState("whatsapp");

  async function refresh() {
    const profile = await api("/me");
    setMe(profile);
    const list = await api("/families");
    setFamilies(list);
    const current = pickFamily(list);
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
    setVerse(await api("/verses/today"));
  }

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
    const pulse = window.setInterval(() => {
      if (document.visibilityState === "visible") refresh().catch(() => {});
    }, 15000);
    return () => window.clearInterval(pulse);
  }, []);

  useEffect(() => {
    if (!qrUrl) return;
    document.querySelector(".join-qr")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [qrUrl]);

  async function createFamily(event) {
    event.preventDefault();
    const created = await api("/families", { method: "POST", body: { name } });
    rememberFamily(created.id);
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

  async function ensureInviteUrl() {
    if (inviteUrl) return inviteUrl;
    const invite = await api(`/families/${family.id}/invites`, { method: "POST", body: { kind: "member" } });
    const url = `${window.location.origin}${invite.path}`;
    setInviteUrl(url);
    return url;
  }

  async function sendJoinLink() {
    const url = await ensureInviteUrl();
    try {
      const how = await shareJoinLink(family.name, url);
      setCopied(how === "shared" ? "Join link ready to send." : "WhatsApp opened with the join link. They tap it, fill in details, and they are in.");
    } catch {
      await navigator.clipboard.writeText(url).catch(() => {});
      setCopied("Join link copied. Send it on WhatsApp. They tap it, fill in details, and they are in.");
    }
  }

  async function copyJoinLink() {
    const url = await ensureInviteUrl();
    await navigator.clipboard.writeText(url).catch(() => {});
    setCopied("Join link copied. Send it on WhatsApp. They tap it, fill in details, and they are in.");
  }

  async function showQr() {
    const url = await ensureInviteUrl();
    setQrUrl(await makeJoinQr(url));
    setCopied("Ask them to open the phone camera and point it at this square.");
  }

  async function copyCode() {
    if (!family?.join_code) return;
    await navigator.clipboard.writeText(family.join_code).catch(() => {});
    setCopied("Backup code copied. Use this only if the link cannot be opened.");
  }

  async function rotateCode() {
    const data = await api(`/families/${family.id}/join-code`, { method: "POST" });
    setFamily({ ...family, join_code: data.join_code });
    setCopied("New backup code is ready. The old code no longer works.");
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
        <p className="lede">Create a room, or open the join link your family sent on WhatsApp. You do not need to type a code.</p>
        <form className="card stack" onSubmit={createFamily}>
          <p className="kicker">Create</p>
          <label className="field">
            <span>Family name</span>
            <input value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <button className="btn saffron wide" type="submit">Create family</button>
        </form>
        <div className="card stack">
          <p className="kicker">Join</p>
          <p className="lede">Ask the keeper to send the join link. Tap it, fill in your details, and you are in.</p>
          {showJoinCode ? (
            <form className="stack" onSubmit={askToJoin}>
              <label className="field">
                <span>Backup family code</span>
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
          ) : (
            <button className="btn ghost wide" type="button" onClick={() => setShowJoinCode(true)}>
              I was given a code instead
            </button>
          )}
        </div>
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

  const pendingMembers = (family?.members || []).filter((member) => member.status === "pending");
  const inviteAction = inviteMode === "link" ? copyJoinLink : inviteMode === "qr" ? showQr : sendJoinLink;
  const inviteLabel = inviteMode === "link" ? "Copy the link" : inviteMode === "qr" ? "Show QR" : "Send on WhatsApp";

  return (
    <section className="stack">
      <div>
        <p className="kicker">Family</p>
        <h1 className="display display-lg">{family?.name}</h1>
      </div>

      <PeopleRail family={family} meId={me?.profile?.id} verse={verse} onAsked={refresh} />

      <Link className="btn wide" to={verse ? `/verse/${verse.id}` : "/chapters"}>Ask about a verse</Link>

      {pendingMembers.length && family?.role === "keeper" ? (
        <div className="card stack">
          {pendingMembers.map((member) => (
            <div className="row" key={member.user_id} style={{ justifyContent: "space-between" }}>
              <div className="row">
                <div className="avatar">{member.display_name.slice(0, 1)}</div>
                <div>
                  <strong>{member.display_name}</strong>
                  <div className="fine">Waiting to enter</div>
                </div>
              </div>
              <button className="btn ghost" onClick={async () => {
                await api(`/families/${family.id}/members/${member.user_id}`, { method: "POST" });
                await refresh();
              }}>Approve</button>
            </div>
          ))}
        </div>
      ) : null}

      {family?.role === "keeper" ? (
        <div className="invite-dial">
          <p className="kicker">Bring someone in</p>
          <div className="invite-modes" role="tablist" aria-label="How to invite">
            {[
              ["whatsapp", "WhatsApp"],
              ["link", "Link"],
              ["qr", "Nearby"],
            ].map(([id, label]) => (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={inviteMode === id}
                className={inviteMode === id ? "on" : ""}
                onClick={() => setInviteMode(id)}
              >
                {label}
              </button>
            ))}
          </div>
          <button className="btn wide" type="button" onClick={inviteAction}>{inviteLabel}</button>
          {inviteMode === "qr" && qrUrl ? <img className="join-qr" src={qrUrl} alt="QR code that opens the family join link" /> : null}
          {copied ? <p className="notice">{copied}</p> : null}
          {showCode ? (
            <div className="stack">
              <p className="family-code">{family.join_code}</p>
              <button className="btn ghost wide" type="button" onClick={copyCode}>Copy backup code</button>
              <button className="btn ghost wide" type="button" onClick={rotateCode}>Make a new code</button>
            </div>
          ) : (
            <button className="text-link invite-backup" type="button" onClick={() => setShowCode(true)}>
              Need a typed code
            </button>
          )}
        </div>
      ) : null}

      <VerseFolders
        memories={memories}
        family={family}
        language={me?.profile?.language}
        onRefresh={refresh}
        onAnswer={setActiveQuestion}
      />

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
          <button className="btn wide" disabled={!blob || !consent || saving} onClick={sendAnswer}>
            {saving ? "Saving…" : "Save this voice"}
          </button>
        </div>
      ) : null}
    </section>
  );
}
