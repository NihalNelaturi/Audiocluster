"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AlertTriangle, ArrowLeft } from "lucide-react";
import ClusterCards from "@/components/ClusterCards";
import ClusterPlot from "@/components/ClusterPlot";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import ResultDownloads from "@/components/ResultDownloads";
import SpectrogramGrid from "@/components/SpectrogramGrid";
import { assetUrl, getJobResults } from "@/lib/api";

export default function ResultsPage() {
  const params = useParams();
  const jobId = params.jobId;
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        setResults(await getJobResults(jobId));
      } catch (err) {
        setError(err.message);
      }
    }
    load();
  }, [jobId]);

  return (
    <main className="app-shell">
      <div className="page animate-fade-in">
        <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-heading text-3xl font-bold text-foreground">Results</h1>
            <p className="metric mt-2 text-sm text-[var(--accent)]">Job {jobId}</p>
          </div>
          <Link className="btn btn-secondary" href={`/dashboard/${jobId}`}>
            <ArrowLeft size={17} aria-hidden="true" />
            Dashboard
          </Link>
        </header>

        <div className="mb-6">
          <ErrorStatusBox message={error} />
        </div>

        {results && (
          <div className="space-y-6 animate-fade-in stagger-1">
            <FinalQualitySummary results={results} />
            <ClusterQualityWarning diagnostics={results.cluster_diagnostics} />
            <RefinementNote diagnostics={results.cluster_diagnostics} />
            <ResultDownloads jobId={jobId} downloads={results.downloads} />
            <div className="grid gap-6 lg:grid-cols-2">
              <ClusterPlot title="UMAP Cluster Plot" src={results.visualizations?.umap_cluster_plot} />
              <ClusterPlot title="Cluster Distribution" src={results.visualizations?.cluster_distribution} />
            </div>
            {results.visualizations?.umap_cluster_plot_interactive && (
              <div className="glass-panel flex flex-wrap items-center justify-between gap-3 p-5">
                <div>
                  <div className="font-heading text-lg font-semibold text-foreground">Interactive UMAP</div>
                  <div className="mt-1 text-sm text-muted">Open the HTML plot for hover labels and dense cluster inspection.</div>
                </div>
                <a
                  className="btn btn-secondary"
                  href={assetUrl(results.visualizations.umap_cluster_plot_interactive)}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open interactive plot
                </a>
              </div>
            )}
            <SpectrogramGrid src={results.visualizations?.spectrogram_grid} />
            <ClusterCards clusters={results.top_clusters || results.clusters} />
          </div>
        )}
      </div>
    </main>
  );
}

function ClusterQualityWarning({ diagnostics }) {
  const largestRatio = diagnostics?.largest_cluster_ratio || 0;
  const clusterCount = diagnostics?.cluster_count || 0;
  const totalSegments = diagnostics?.total_segments || 0;
  const noiseRatio = diagnostics?.uncertain_noise_ratio || 0;
  const shouldWarn =
    clusterCount > 50 ||
    (clusterCount < 5 && totalSegments > 500) ||
    largestRatio > 0.5 ||
    noiseRatio > 0.25;

  if (!shouldWarn) return null;

  const overFragmented = clusterCount > 50;
  const highNoise = noiseRatio > 0.25;
  const message = overFragmented
    ? "Clusters are over-fragmented. Review the smallest clusters or use a coarser clustering profile."
    : highNoise
      ? "A large share of segments were assigned to uncertain_noise. Try a less sensitive clustering profile."
      : largestRatio > 0.5
        ? "A large mixed cluster remains after refinement. Review that cluster manually."
        : "Very few clusters were produced for a large dataset. Review clustering profile settings.";

  return (
    <div className="glass-panel flex items-start gap-3 border-[var(--danger)] bg-[var(--danger)]/10 p-5 text-[var(--danger)]">
      <AlertTriangle size={22} aria-hidden="true" className="shrink-0 mt-0.5" />
      <div>
        <div className="font-heading font-semibold text-lg">Cluster quality warning</div>
        <div className="mt-1 text-sm opacity-90">{message}</div>
        <div className="metric mt-3 text-xs opacity-80">
          largest ratio {(largestRatio * 100).toFixed(1)}% / clusters {clusterCount} / uncertain_noise{" "}
          {diagnostics?.uncertain_noise_count ?? 0}
        </div>
      </div>
    </div>
  );
}

function RefinementNote({ diagnostics }) {
  const applied = Boolean(diagnostics?.refinement_applied);
  const hasWarning =
    (diagnostics?.cluster_count || 0) > 50 ||
    ((diagnostics?.cluster_count || 0) < 5 && (diagnostics?.total_segments || 0) > 500) ||
    (diagnostics?.largest_cluster_ratio || 0) > 0.5 ||
    (diagnostics?.uncertain_noise_ratio || 0) > 0.25;

  if (!applied || hasWarning) return null;

  return (
    <div className="glass-panel border-[var(--accent)] bg-[var(--accent-glow)] p-5 text-[var(--accent)]">
      <div className="font-heading font-semibold text-lg">Refinement applied</div>
      <div className="mt-1 text-sm opacity-90">
        Refinement applied to improve large-cluster separation.
      </div>
    </div>
  );
}

function embeddingModeLabel(metadata) {
  const source = metadata?.embedding_source;
  return source === "beats" ? "Real BEATs" : source === "hybrid_beats_logmel" ? "Hybrid BEATs + log-mel" : "Fallback log-mel";
}

function FinalQualitySummary({ results }) {
  const summary = results.summary || {};
  const diagnostics = results.cluster_diagnostics || {};
  const metadata = results.embedding_metadata || {};
  const largest = summary.largest_cluster;
  const largestRatio = diagnostics.largest_cluster_ratio ?? 0;
  const metrics = [
    { label: "Total segments", value: summary.total_segments ?? diagnostics.total_segments ?? "-" },
    { label: "Cluster count", value: summary.cluster_count ?? diagnostics.cluster_count ?? "-" },
    {
      label: "Largest cluster",
      value: largest?.cluster_name || diagnostics.largest_cluster_name || "-",
      detail: largest?.number_of_segments ? `${largest.number_of_segments} segments` : diagnostics.largest_cluster_size ? `${diagnostics.largest_cluster_size} segments` : "",
      long: true,
    },
    { label: "Largest cluster ratio", value: `${(largestRatio * 100).toFixed(1)}%` },
    { label: "uncertain_noise", value: summary.uncertain_noise_count ?? diagnostics.uncertain_noise_count ?? 0 },
    { label: "Refinement applied", value: diagnostics.refinement_applied ? "Yes" : "No" },
    { label: "Embedding mode", value: embeddingModeLabel(metadata) },
    { label: "Device", value: metadata.device || "unknown" },
  ];

  return (
    <div className="glass-panel p-6">
      <div className="mb-4 font-heading text-lg font-semibold text-foreground">Final Quality Summary</div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {metrics.map((metric) => (
          <div key={metric.label} className="rounded-xl border border-[var(--border)] bg-panel p-4">
            <div className="text-sm font-medium text-muted uppercase tracking-wider">{metric.label}</div>
            <div className={`metric mt-2 break-words font-bold text-foreground ${metric.long ? "text-base leading-snug" : "text-3xl text-[var(--accent)]"}`}>
              {metric.value}
            </div>
            {metric.detail && <div className="mt-2 text-xs font-mono text-[var(--accent)] opacity-80">{metric.detail}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}
