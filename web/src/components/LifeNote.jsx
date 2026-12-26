function splitLife(example) {
  const text = String(example || "").trim();
  if (!text) return null;
  const en = text.match(/Lesson:\s*([\s\S]*?)\n\nTry this:\s*([\s\S]*?)\n\nToday:\s*([\s\S]*)/i);
  if (en) return { lesson: en[1].trim(), practice: en[2].trim(), tonight: en[3].trim() };
  const hi = text.match(/पाठ:\s*([\s\S]*?)\n\nआजमाएँ:\s*([\s\S]*?)\n\nआज:\s*([\s\S]*)/);
  if (hi) return { lesson: hi[1].trim(), practice: hi[2].trim(), tonight: hi[3].trim(), hi: true };
  return { lesson: text, practice: "", tonight: "" };
}

export default function LifeNote({ example }) {
  const parts = splitLife(example);
  if (!parts) return <p className="fine">No real-life note yet.</p>;
  const labels = parts.hi
    ? ["यह दिल के पास", "घर में", "आज रात"]
    : ["Close to home", "In the house", "Tonight"];
  return (
    <div className="life-note">
      <article>
        <p className="kicker">{labels[0]}</p>
        <p>{parts.lesson}</p>
      </article>
      {parts.practice ? (
        <article>
          <p className="kicker">{labels[1]}</p>
          <p>{parts.practice}</p>
        </article>
      ) : null}
      {parts.tonight ? (
        <article>
          <p className="kicker">{labels[2]}</p>
          <p>{parts.tonight}</p>
        </article>
      ) : null}
    </div>
  );
}
