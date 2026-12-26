import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import AudioPlayer from "../components/AudioPlayer";
import DoneToast from "../components/DoneToast";
import PeopleRail from "../components/PeopleRail";
import ProgressRing from "../components/ProgressRing";
import TranslateToggle from "../components/TranslateToggle";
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

export default function Today() {
  const [verse, setVerse] = useState(null);
  const [me, setMe] = useState(null);
  const [family, setFamily] = useState(null);
  const [memories, setMemories] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState("");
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
    const pulse = window.setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, 15000);
    return () => {
      document.removeEventListener("visibilitychange", onVisible);
      window.clearInterval(pulse);
    };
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
  const started = (me.verses_read || 0) > 0 || readsToday > 0;
  const pace = started ? "Continue" : "Start";
  const nextStep = !family
    ? "Create a family so you can ask and keep voices."
    : family.status === "pending"
      ? "Wait for the keeper to let you in."
      : !readDone
        ? `${pace} with verse ${verseLabel}.`
        : !askedThisVerse
          ? `Ask how the family has lived ${verseLabel}.`
          : !keptThisVerse
            ? "A question is out. Keep the voice when it arrives."
            : "Today’s verse is read, asked, and kept.";

  return (
    <section className="home house-home">
      <DoneToast open={Boolean(toast)} text={toast} onClose={() => setToast("")} />
      <header className="home-hero">
        <div className="home-hero-copy">
          <p className="kicker">{greeting()}{name ? `, ${name}` : ""}</p>
          <h1 className="display display-lg">{familyName || "Your house"}</h1>
          <p className="lede">{nextStep}</p>
          <Link className="home-ring" to={`/verse/${verse.id}`} aria-label={`${readsToday} of ${dailyTarget} today`}>
            <ProgressRing value={Math.min(readsToday, dailyTarget)} total={dailyTarget} />
            <span>{readsToday >= dailyTarget ? "Today done" : `${readsToday} of ${dailyTarget}`}</span>
          </Link>
        </div>
      </header>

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
          <PeopleRail family={family} meId={me.profile?.id} verse={verse} onAsked={load} />
          {pendingMembers.length && keeper ? (
            <Link className="home-alert" to="/family">
              <strong>{pendingMembers.length} waiting to enter</strong>
              <span>Approve them before they can hear the house.</span>
            </Link>
          ) : null}
          {waiting.length && keeper ? (
            <Link className="home-alert" to="/family">
              <strong>{waiting[0].answer.speaker_name} sent a voice</strong>
              <span>Open Family and keep it under {waiting[0].question.chapter}.{waiting[0].question.verse}.</span>
            </Link>
          ) : null}
          {unanswered.length ? (
            <Link className="home-alert" to="/family">
              <strong>{unanswered[0].body}</strong>
              <span>{unanswered[0].chapter}.{unanswered[0].verse} is still waiting for a voice.</span>
            </Link>
          ) : null}
        </>
      )}

      <article className="home-verse">
        <div className="meta-line">
          <span className="kicker">{pace}</span>
          <span>{verseLabel}</span>
        </div>
        <p className="sanskrit home-sanskrit">{verse.sanskrit}</p>
        <p className="lede">{verse.meaning}</p>
        <AudioPlayer
          src={audioUrl}
          fallbackText={`${verse.sanskrit}. ${verse.meaning}`}
          label="Listen to this verse"
          prepareSrc={prepareListen}
          timeline
        />
        <div className="action-row">
          <Link className="btn" to={`/verse/${verse.id}`}>{pace} {verseLabel}</Link>
          <button className="btn ghost" disabled={busy} onClick={markDone}>
            {readsToday >= dailyTarget ? "Read again" : "Done"}
          </button>
        </div>
        {activeFamily ? (
          <Link className="text-link" to={`/verse/${verse.id}`}>Ask the family about this verse</Link>
        ) : null}
      </article>

      {voice ? (
        <article className="home-panel home-voice">
          <p className="kicker">Latest voice · {voice.question.chapter}.{voice.question.verse}</p>
          <div className="row">
            <div className="avatar">{voice.answer.speaker_name.slice(0, 1)}</div>
            <div>
              <strong>{voice.answer.speaker_name}</strong>
              <div className="fine">{voice.question.body}</div>
            </div>
          </div>
          <AudioPlayer src={voice.answer.audio_url} label={`Play ${voice.answer.speaker_name}`} />
          {voice.answer.transcript && family?.id ? (
            <TranslateToggle familyId={family.id} answer={voice.answer} language={me.profile?.language} />
          ) : null}
        </article>
      ) : null}
    </section>
  );
}
