import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import DoneToast from "../components/DoneToast";
import { PageSkeleton } from "../components/Skeleton";
import VerseFolders from "../components/VerseFolders";
import VerseReader from "../components/VerseReader";
import { api } from "../lib/api";

export default function Verse() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [verse, setVerse] = useState(null);
  const [question, setQuestion] = useState("How have you lived this teaching in our family?");
  const [families, setFamilies] = useState([]);
  const [family, setFamily] = useState(null);
  const [memories, setMemories] = useState([]);
  const [language, setLanguage] = useState("en");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState("");
  const touchX = useRef(null);

  const closeToast = useCallback(() => setToast(""), []);

  useEffect(() => {
    setVerse(null);
    setNote("");
    api(`/verses/${id}`).then(setVerse);
    api("/me").then((profile) => setLanguage(profile.profile?.language || "en")).catch(() => {});
    api("/families").then(async (list) => {
      setFamilies(list);
      const current = list.find((item) => item.status === "active");
      if (!current) {
        setFamily(null);
        setMemories([]);
        return;
      }
      const [detail, house] = await Promise.all([
        api(`/families/${current.id}`),
        api(`/families/${current.id}/memories`),
      ]);
      setFamily(detail);
      setMemories(house.filter((question) => String(question.verse_id) === String(id)));
    }).catch(() => setFamilies([]));
    window.scrollTo(0, 0);
  }, [id]);

  const go = useCallback(
    (nextId) => {
      if (nextId) navigate(`/verse/${nextId}`);
    },
    [navigate],
  );

  useEffect(() => {
    function onKey(event) {
      if (event.target.closest("input, textarea, select")) return;
      if (event.key === "ArrowLeft") go(verse?.prev_id);
      if (event.key === "ArrowRight") go(verse?.next_id);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go, verse]);

  async function markDone() {
    await api("/reads", { method: "POST", body: { verse_id: verse.id } });
    setVerse({ ...verse, read: true });
    setToast(`${verse.chapter}.${verse.verse} is done for today`);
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

  function onTouchStart(event) {
    if (event.target.closest("input, textarea, button, a")) {
      touchX.current = null;
      return;
    }
    touchX.current = event.changedTouches[0].clientX;
  }

  function onTouchEnd(event) {
    if (touchX.current == null) return;
    const delta = event.changedTouches[0].clientX - touchX.current;
    touchX.current = null;
    if (Math.abs(delta) < 56) return;
    if (delta < 0) go(verse?.next_id);
    else go(verse?.prev_id);
  }

  if (!verse) return <PageSkeleton />;

  const progress = verse.chapter_count ? (verse.verse / verse.chapter_count) * 100 : 0;

  return (
    <section className="verse-page" onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      <DoneToast open={Boolean(toast)} text={toast} onClose={closeToast} />
      <div className="verse-switch">
        <button
          type="button"
          className="verse-step"
          onClick={() => go(verse.prev_id)}
          disabled={!verse.prev_id}
          aria-label="Previous verse"
        >
          ←
        </button>
        <div className="verse-switch-meta">
          <p className="kicker">{verse.chapter_name || `Chapter ${verse.chapter}`}</p>
          <strong>
            {verse.chapter}.{verse.verse}
          </strong>
          <span>
            {verse.verse} of {verse.chapter_count || "—"}
          </span>
        </div>
        <button
          type="button"
          className="verse-step"
          onClick={() => go(verse.next_id)}
          disabled={!verse.next_id}
          aria-label="Next verse"
        >
          →
        </button>
      </div>
      <div className="verse-meter" aria-hidden="true">
        <span style={{ width: `${progress}%` }} />
      </div>
      <VerseReader
        verse={verse}
        askPanel={
          <div className="stack">
            <label className="field">
              <span>Question</span>
              <textarea value={question} onChange={(e) => setQuestion(e.target.value)} />
            </label>
            <button className="btn wide" disabled={busy} onClick={ask}>
              Copy elder link
            </button>
            {note ? <p className="notice">{note}</p> : null}
            {family ? (
              <VerseFolders
                memories={memories}
                family={family}
                language={language}
                onRefresh={async () => {
                  const house = await api(`/families/${family.id}/memories`);
                  setMemories(house.filter((question) => String(question.verse_id) === String(id)));
                }}
              />
            ) : (
              <p className="fine">Create a family first, then ask and keep voices under this verse.</p>
            )}
          </div>
        }
      />
      <div className="verse-actions">
        <button type="button" className="btn ghost" onClick={() => go(verse.prev_id)} disabled={!verse.prev_id}>
          Previous
        </button>
        <button type="button" className="btn" onClick={markDone}>
          {verse.read ? "Kept today" : "Done"}
        </button>
        <button type="button" className="btn ghost" onClick={() => go(verse.next_id)} disabled={!verse.next_id}>
          Next
        </button>
      </div>
      <p className="fine verse-credit">
        <Link to={`/chapter/${verse.chapter}`}>Back to chapter</Link>
        {" · "}
        Bhagavad Gita verse data from <a href="https://readgita.com">readgita.com</a>.
      </p>
    </section>
  );
}
