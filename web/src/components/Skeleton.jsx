export default function Skeleton({ height = 18, width = "100%" }) {
  return <div className="skeleton" style={{ height, width }} />;
}

export function PageSkeleton() {
  return (
    <div className="stack" aria-busy="true" aria-label="Loading">
      <Skeleton height={14} width="30%" />
      <Skeleton height={48} width="80%" />
      <Skeleton height={88} />
      <Skeleton height={64} />
      <Skeleton height={52} />
    </div>
  );
}
