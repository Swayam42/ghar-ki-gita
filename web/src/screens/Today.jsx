import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import AudioPlayer from "../components/AudioPlayer";
import DoneToast from "../components/DoneToast";
import { IconFamily, IconMe } from "../components/Icons";
import ProgressRing from "../components/ProgressRing";
import { PageSkeleton } from "../components/Skeleton";
import { api, getToken } from "../lib/api";

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function latestVoice(memories) {
  for (const question of memories) {
    const ready = (question.answers || []).find((answer) => answer.status === "ready" && answer.audio_url);
    if (ready) return { question, answer: ready };
  }
  return null;
}

function waitingVoices(memories) {
  return memories.flatMap((question) =>
    (question.answers || [])
      .filter((answer) => answer.status === "pending_review")
      .map((answer) => ({ question, answer }))
  );
}

function openQuestions(memories) {
  return memories.filter((question) => !(question.answers || []).some((answer) => answer.status === "ready"));
}

function IconAsk() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M5 6.5h14v9.2H9.2L5 19.2V6.5z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
    </svg>
  );
}

function IconVerses() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M7 5.5h10.5A1.5 1.5 0 0 1 19 7v12.5H8.5A1.5 1.5 0 0 1 7 18V5.5z" stroke="currentColor" strokeWidth="1.7" />
      <path d="M7 5.5A1.5 1.5 0 0 0 5.5 7v11" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

function IconInvite() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="10" cy="9" r="2.6" stroke="currentColor" strokeWidth="1.7" />
      <path d="M5.2 17.6c.7-2.3 2.4-3.5 4.8-3.5 1.5 0 2.8.5 3.7 1.4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M17 11.2v5.2M14.4 13.8H19.6" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

export default function Today() {
  const [verse, setVerse] = useState(null);
  const [me, setMe] = useState(null);
  const [family, setFamily] = useState(null);
  const [memories, setMemories] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState("");
  const [inviteNote, setInviteNote] = useState("");
  const [audioUrl, setAudioUrl] = useState(null);
  const loadSeq = useRef(0);

  async function load() {
    const seq = ++loadSeq.current;
    try {
      const [today, profile, families] = await Promise.all([
        api("/verses/today"),
        api("/me"),
        api("/families"),
      ]);
      if (seq !== loadSeq.current) return;
      setVerse(today);
      setMe(profile);
      setAudioUrl(today.audio_url || null);
      const current = families.find((item) => item.status === "active") || families[0] || null;
      if (!current) {
        setFamily(null);
        setMemories([]);
        return;
      }
      if (current.status !== "active") {
        setFamily(current);
        setMemories([]);
        return;
      }
      const [detail, house] = await Promise.all([
        api(`/families/${current.id}`),
        api(`/families/${current.id}/memories`),
      ]);
      if (seq !== loadSeq.current) return;
      setFamily({ ...detail, status: current.status });
      setMemories(house);
      setError("");
    } catch (err) {
      if (seq !== loadSeq.current) return;
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
    function onVisible() {
      if (document.visibilityState === "visible") load();
    }
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, []);

  async function markDone() {
    setBusy(true);
    try {
      await api("/reads", { method: "POST", body: { verse_id: verse.id } });
      setToast(`${verse.chapter}.${verse.verse} is done for today`);
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function copyInvite() {
    if (!family?.id) return;
    try {
      const invite = await api(`/families/${family.id}/invites`, { method: "POST", body: { kind: "member" } });
      const url = `${window.location.origin}${invite.path}`;
      await navigator.clipboard.writeText(url).catch(() => {});
      setInviteNote("Invite copied. Share it only with family.");
    } catch (err) {
      setError(err.message);
    }
  }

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

  if (error && (!verse || !me)) return <p>{error}</p>;
  if (!verse || !me) return <PageSkeleton />;

  const name = me.profile?.display_name;
  const dailyTarget = me.profile?.daily_target || verse.daily_target || 3;
  const readsToday = me.reads_today || 0;
  const members = family?.members || [];
  const activeMembers = members.filter((item) => item.status === "active");
  const pendingMembers = members.filter((item) => item.status === "pending");
  const waiting = waitingVoices(memories);
  const unanswered = openQuestions(memories);
  const voice = latestVoice(memories);
  const familyName = family?.name || family?.family_name;
  const keeper = family?.role === "keeper";
  const activeFamily = family?.status === "active";
  const verseLabel = `${verse.chapter}.${verse.verse}`;
  const askedThisVerse = memories.some((question) => question.verse_id === verse.id);
  const keptThisVerse = memories.some((question) =>
    question.verse_id === verse.id && (question.answers || []).some((answer) => answer.status === "ready")
  );
  const readDone = readsToday > 0;

  return (
    <section className="home house-home">
      <DoneToast open={Boolean(toast)} text={toast} onClose={() => setToast("")} />
      <header className="home-hero">
        <div className="home-hero-copy">
          <p className="kicker">{greeting()}{name ? `, ${name}` : ""}</p>
          <h1 className="display display-lg">{familyName || "Your house"}</h1>
          <p className="lede">Ask the people who raised you. Keep their voices.</p>
          <Link className="home-ring" to={`/verse/${verse.id}`} aria-label={`${readsToday} of ${dailyTarget} today`}>
            <ProgressRing value={Math.min(readsToday, dailyTarget)} total={dailyTarget} />
            <span>{readsToday >= dailyTarget ? "Today done" : `${readsToday} of ${dailyTarget}`}</span>
          </Link>
        </div>
        <img className="home-hero-art" src="/art/family-circle.webp" alt="" />
      </header>

      <div className="home-metrics">
        <Link className="home-metric" to="/me">
          <p className="kicker">Streak</p>
          <strong>{me.streak || 0}</strong>
          <span>{me.streak === 1 ? "day" : "days"}</span>
        </Link>
        <Link className="home-metric" to={`/verse/${verse.id}`}>
          <p className="kicker">Continue</p>
          <strong>{verseLabel}</strong>
          <span>{verse.chapter_name || `Chapter ${verse.chapter}`}</span>
        </Link>
        <Link className="home-metric" to="/chapters">
          <p className="kicker">Kept</p>
          <strong>{me.verses_read || 0}</strong>
          <span>of 700</span>
        </Link>
      </div>

      {error ? <p className="notice">{error}</p> : null}

      {!family ? (
        <article className="home-panel">
          <p className="kicker">Family</p>
          <h2 className="display">Start the house</h2>
          <p className="lede">Create a family, invite the people who raised you, and keep their voices.</p>
          <Link className="btn wide" to="/family">Create a family</Link>
        </article>
      ) : family.status === "pending" ? (
        <article className="home-panel">
          <p className="kicker">Family</p>
          <h2 className="display">Waiting to enter</h2>
          <p className="lede">The keeper of {familyName} still needs to approve you.</p>
          <Link className="btn ghost wide" to="/family">See request</Link>
        </article>
      ) : (
        <>
          <div className="home-people-row">
            <div className="home-people-scroll">
              {activeMembers.map((member) => (
                <Link className="home-person" key={member.user_id} to="/family">
                  <div className="avatar">{member.display_name.slice(0, 1)}</div>
                  <span>{member.display_name}</span>
                </Link>
              ))}
              {keeper ? (
                <button className="home-person home-person-add" type="button" onClick={copyInvite}>
                  <div className="avatar">+</div>
                  <span>Invite</span>
                </button>
              ) : (
                <Link className="home-person" to="/family">
                  <div className="avatar">+</div>
                  <span>House</span>
                </Link>
              )}
            </div>
            <Link className="text-link" to="/family">Open house</Link>
          </div>
          {inviteNote ? <p className="notice">{inviteNote}</p> : null}

          <div className="home-loop" aria-label="Today in the house">
            <Link className={`home-step ${readDone ? "on" : ""}`} to={`/verse/${verse.id}`}>
              <em>01</em>
              <strong>Read</strong>
              <span>{readDone ? `${readsToday} kept today` : `Open ${verseLabel}`}</span>
            </Link>
            <Link className={`home-step ${askedThisVerse ? "on" : ""}`} to={activeFamily ? `/verse/${verse.id}` : "/family"}>
              <em>02</em>
              <strong>Ask</strong>
              <span>{askedThisVerse ? "Question sent" : "Ask the family"}</span>
            </Link>
            <Link className={`home-step ${keptThisVerse ? "on" : ""}`} to="/family">
              <em>03</em>
              <strong>Keep</strong>
              <span>{keptThisVerse ? "Voice saved" : "Hear an answer"}</span>
            </Link>
          </div>

          {pendingMembers.length && keeper ? (
            <Link className="home-alert" to="/family">
              <strong>{pendingMembers.length} waiting to enter</strong>
              <span>Approve them before they can hear the house.</span>
            </Link>
          ) : null}
          {waiting.length && keeper ? (
            <Link className="home-alert" to="/family">
              <strong>{waiting[0].answer.speaker_name} sent a voice</strong>
              <span>Review it before the family can hear it.</span>
            </Link>
          ) : null}
          {unanswered.length ? (
            <Link className="home-alert" to="/family">
              <strong>{unanswered[0].body}</strong>
              <span>{unanswered[0].chapter}.{unanswered[0].verse} is still waiting for a voice.</span>
            </Link>
          ) : null}

          {voice ? (
            <article className="home-panel home-voice">
              <p className="kicker">Latest voice</p>
              <div className="row">
                <div className="avatar">{voice.answer.speaker_name.slice(0, 1)}</div>
                <div>
                  <strong>{voice.answer.speaker_name}</strong>
                  <div className="fine">{voice.question.chapter}.{voice.question.verse} · {voice.question.body}</div>
                </div>
              </div>
              <AudioPlayer src={voice.answer.audio_url} label={`Play ${voice.answer.speaker_name}`} />
              {voice.answer.transcript ? <p className="fine">{voice.answer.transcript}</p> : null}
            </article>
          ) : (
            <article className="home-panel">
              <p className="kicker">The house is quiet</p>
              <h2 className="display">No voices yet</h2>
              <p className="lede">Ask how someone has lived {verseLabel}, then keep the recording.</p>
              <Link className="btn wide" to={`/verse/${verse.id}`}>Ask about {verseLabel}</Link>
            </article>
          )}
        </>
      )}

      <article className="home-verse">
        <div className="meta-line">
          <span className="kicker">Continue</span>
          <span>{verseLabel}</span>
        </div>
        <p className="sanskrit home-sanskrit">{verse.sanskrit}</p>
        <p className="lede">{verse.meaning}</p>
        {verse.example ? (
          <div className="home-life">
            <p className="kicker">Real life</p>
            <p className="life-example">{verse.example}</p>
          </div>
        ) : null}
        <AudioPlayer
          src={audioUrl}
          fallbackText={`${verse.sanskrit}. ${verse.meaning}`}
          label="Listen to this verse"
          prepareSrc={prepareListen}
          timeline
        />
        <div className="action-row">
          <Link className="btn" to={`/verse/${verse.id}`}>Open verse</Link>
          <button className="btn ghost" disabled={busy} onClick={markDone}>
            {readsToday >= dailyTarget ? "Read again" : "Done"}
          </button>
        </div>
      </article>

      <div className="home-tiles">
        <Link className="home-tile" to={activeFamily ? `/verse/${verse.id}` : "/family"}>
          <IconAsk />
          <strong>Ask</strong>
          <span>Send {verseLabel} to the family</span>
        </Link>
        <Link className="home-tile" to="/family">
          <IconFamily />
          <strong>Memories</strong>
          <span>Play the voices already kept</span>
        </Link>
        {keeper ? (
          <button className="home-tile" type="button" onClick={copyInvite}>
            <IconInvite />
            <strong>Invite</strong>
            <span>Copy a private family link</span>
          </button>
        ) : (
          <Link className="home-tile" to="/family">
            <IconFamily />
            <strong>People</strong>
            <span>See who is in the house</span>
          </Link>
        )}
        <Link className="home-tile" to="/chapters">
          <IconVerses />
          <strong>Verses</strong>
          <span>Continue from {verseLabel}</span>
        </Link>
        <Link className="home-tile home-tile-wide" to="/me">
          <IconMe />
          <strong>You</strong>
          <span>Streak {me.streak || 0} · language, target, export</span>
        </Link>
      </div>
    </section>
  );
}
