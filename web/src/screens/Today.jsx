import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ProgressRing from "../components/ProgressRing";
import { PageSkeleton } from "../components/Skeleton";
import VerseReader from "../components/VerseReader";
import { api } from "../lib/api";

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

export default function Today() {
  const [verse, setVerse] = useState(null);
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const [today, profile] = await Promise.all([api("/verses/today"), api("/me")]);
      setVerse(today);
      setMe(profile);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, []);

  async function markDone() {
    setBusy(true);
    setVerse((current) => current ? { ...current, reads_today: current.reads_today + 1 } : current);
    try {
      await api("/reads", { method: "POST", body: { verse_id: verse.id } });
      await load();
    } finally {
      setBusy(false);
    }
  }

  if (error) return <p>{error}</p>;
  if (!verse) return <PageSkeleton />;

  const name = me?.profile?.display_name;

  return (
    <section>
      <div className="today-head">
        <div>
          <p className="kicker">{greeting()}{name ? `, ${name}` : ""}</p>
          <h1 className="display display-lg">Today</h1>
        </div>
        <ProgressRing value={verse.reads_today} total={verse.daily_target} />
      </div>

      <VerseReader verse={verse} />

      <div className="actions">
        <button className="btn saffron wide" disabled={busy} onClick={markDone}>
          {verse.reads_today >= verse.daily_target ? "Read again" : "Done"}
        </button>
        <div className="action-row">
          <Link className="btn ghost" to={`/verse/${verse.id}`}>Ask the family</Link>
          <Link className="btn ghost" to="/chapters">All chapters</Link>
        </div>
        <p className="fine">
          {verse.verses_read} of 700 verses kept
          {me?.streak ? ` · ${me.streak}-day streak` : ""}
        </p>
      </div>
    </section>
  );
}
