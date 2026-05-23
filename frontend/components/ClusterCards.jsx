"use client";

export default function ClusterCards({ clusters = [] }) {
  const topClusters = [...clusters]
    .sort((a, b) => (b.number_of_segments || 0) - (a.number_of_segments || 0) || String(a.cluster_name).localeCompare(String(b.cluster_name)))
    .slice(0, 20);

  return (
    <div className="glass-panel p-6">
      <div className="mb-2 font-heading text-lg font-semibold text-foreground">Top Clusters</div>
      <div className="mb-4 text-sm text-muted">Largest clusters by segment count.</div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {topClusters.length === 0 ? (
          <div className="text-sm text-muted">No cluster summary available.</div>
        ) : (
          topClusters.map((cluster, i) => (
            <div key={cluster.cluster_name} className="interactive rounded-xl border border-[var(--border)] bg-panel p-4 transition-all animate-fade-in" style={{ animationDelay: `${i * 50}ms` }}>
              <div className="flex items-start justify-between gap-3">
                <div className="break-words text-sm font-semibold leading-snug text-foreground">{cluster.cluster_name}</div>
                <div className="metric rounded bg-[var(--accent-glow)] px-2 py-1 text-xs text-[var(--accent)] border border-[var(--accent-glow)]">{cluster.number_of_segments}</div>
              </div>
              <div className="mt-3 text-sm text-muted line-clamp-2">{cluster.quality_notes}</div>
              <div className="mt-4 truncate text-xs font-mono text-[var(--accent)] opacity-80">{cluster.representative_files}</div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
