import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PageSkeleton } from "../components/Skeleton";
import { api } from "../lib/api";

export default function Chapter() {
  const { chapter } = useParams();
  const [verses, setVerses] = useState(null);
  const [meta, setMeta] = useState(null);

  useEffect(() => {
    api(`/verses?chapter=${chapter}`).then(setVerses).catch(() => setVerses([]));
    api("/chapters").then((list) => setMeta(list.find((item) => String(item.chapter) === String(chapter)))).catch(() => {});
  }, [chapter]);

  if (!verses) return <PageSkeleton />;

  return (
    <section>
      <p className="kicker">Chapter {chapter}</p>
      <h1 className="display display-lg">{meta?.name_english || "Verses"}</h1>
      {meta?.name_sanskrit ? <p className="sanskrit" style={{ fontSize: "1.3rem", marginTop: 10 }}>{meta.name_sanskrit}</p> : null}
      {meta?.summary ? <p className="lede" style={{ marginTop: 12 }}>{meta.summary}</p> : null}
      <div style={{ marginTop: 12 }}>
        {verses.map((verse) => (
          <Link key={verse.id} to={`/verse/${verse.id}`} className="verse-row">
            <span className="verse-num">{verse.verse}</span>
            <span className="sanskrit" style={{ fontSize: "1.15rem" }}>{verse.sanskrit}</span>
            <span className="fine">{verse.read ? "Read" : "Open"}</span>
          </Link>
        ))}
      </div>
    </section>
  );
}
