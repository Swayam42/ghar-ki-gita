import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PageSkeleton } from "../components/Skeleton";
import { api } from "../lib/api";

export default function Chapters() {
  const [chapters, setChapters] = useState(null);

  useEffect(() => {
    api("/chapters").then(setChapters).catch(() => setChapters([]));
  }, []);

  if (!chapters) return <PageSkeleton />;

  return (
    <section>
      <p className="kicker">Eighteen songs</p>
      <h1 className="display display-lg">The Gita</h1>
      <p className="lede" style={{ marginTop: 12 }}>Open a chapter. Each verse keeps Sanskrit, meaning, and an everyday example.</p>
      <div style={{ marginTop: 18 }}>
        {chapters.map((chapter) => (
          <Link className="chapter-link" key={chapter.chapter} to={`/chapter/${chapter.chapter}`}>
            <span className="chapter-num">{String(chapter.chapter).padStart(2, "0")}</span>
            <span>
              <strong>{chapter.name_english}</strong>
              <div className="fine">{chapter.name_sanskrit}</div>
              <div className="bar"><span style={{ width: `${(chapter.read_count / chapter.verse_count) * 100}%` }} /></div>
            </span>
            <span className="fine">{chapter.read_count}/{chapter.verse_count}</span>
          </Link>
        ))}
      </div>
    </section>
  );
}
