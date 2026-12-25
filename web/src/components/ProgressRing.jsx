export default function ProgressRing({ value = 0, total = 1, label }) {
  const pct = Math.max(0, Math.min(1, total ? value / total : 0));
  const r = 28;
  const c = 2 * Math.PI * r;
  return (
    <div className="ring" aria-label={label || `${value} of ${total}`}>
      <svg width="72" height="72" viewBox="0 0 72 72">
        <circle cx="36" cy="36" r={r} fill="none" stroke="var(--line)" strokeWidth="1.4" />
        <circle
          cx="36"
          cy="36"
          r={r}
          fill="none"
          stroke="var(--ink)"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeDasharray={`${c * pct} ${c}`}
        />
      </svg>
      <span>{value}/{total}</span>
    </div>
  );
}
