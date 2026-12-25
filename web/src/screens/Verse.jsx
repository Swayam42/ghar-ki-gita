import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { PageSkeleton } from "../components/Skeleton";
import VerseReader from "../components/VerseReader";
import { api } from "../lib/api";

export default function Verse() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [verse, setVerse] = useState(null);
  const [question, setQuestion] = useState("How have you lived this teaching in our family?");
  const [families, setFamilies] = useState([]);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api(`/verses/${id}`).then(setVerse);
    api("/families").then(setFamilies).catch(() => setFamilies([]));
  }, [id]);

  async function markDone() {
    await api("/reads", { method: "POST", body: { verse_id: verse.id } });
    setVerse({ ...verse, read: true });
  }

  async function ask() {
    const family = families.find((item) => item.status === "active");
    if (!family) {
      navigate("/family");
      return;
    }
    setBusy(true);
    try {
      const created = await api(`/families/${family.id}/questions`, {
        method: "POST",
        body: { verse_id: verse.id, body: question },
      });
      const invite = await api(`/families/${family.id}/invites`, {
        method: "POST",
        body: { kind: "elder", question_id: created.id },
      });
      const url = `${window.location.origin}${invite.path}`;
      await navigator.clipboard.writeText(url).catch(() => {});
      setNote("Elder link copied. It opens this one question only.");
    } finally {
      setBusy(false);
    }
  }

  if (!verse) return <PageSkeleton />;

  return (
    <section>
      <VerseReader verse={verse} />
      <div className="actions">
        <button className="btn saffron wide" onClick={markDone}>{verse.read ? "Read today" : "Done"}</button>
        <Link className="btn ghost wide" to={`/chapter/${verse.chapter}`}>Back to chapter</Link>
      </div>
      <div className="card stack" style={{ marginTop: 18 }}>
        <p className="kicker">Ask the family</p>
        <label className="field">
          <span>Question</span>
          <textarea value={question} onChange={(e) => setQuestion(e.target.value)} />
        </label>
        <button className="btn wide" disabled={busy} onClick={ask}>Create elder link</button>
        {note ? <p className="notice">{note}</p> : null}
      </div>
      <p className="fine" style={{ marginTop: 18 }}>
        Bhagavad Gita verse data from <a href="https://readgita.com">readgita.com</a>.
      </p>
    </section>
  );
}
