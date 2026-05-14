"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import ClusterCards from "@/components/ClusterCards";
import ClusterPlot from "@/components/ClusterPlot";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import ModelInfoCard from "@/components/ModelInfoCard";
import ResultDownloads from "@/components/ResultDownloads";
import SpectrogramGrid from "@/components/SpectrogramGrid";
import { MetricCard, Panel, StatusBadge } from "@/components/ui";
import { getJobResults } from "@/lib/api";

export default function ResultsPage() {
  const { jobId } = useParams();
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getJobResults(jobId).then(setResults).catch((err) => setError(err.message));
  }, [jobId]);

  const quality = results?.quality || {};
  const model = results?.model || {};
  const totalSegments = quality.total_segments || 0;

  return (
    <main className="mx-auto max-w-7xl px-5 py-8">
      <header className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="mb-3 flex flex-wrap gap-2">
            <StatusBadge tone="green">Results ready</StatusBadge>
            <StatusBadge tone={model?.device === "cuda" ? "cyan" : "slate"}>{model?.device || "device unknown"}</StatusBadge>
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950">Cluster Review Workspace</h1>
          <p className="mt-2 text-sm text-slate-600">Job {jobId}</p>
        </div>
      </header>
      <ErrorStatusBox error={error} />
      {results && (
        <div className="grid gap-6">
          <div className="sticky top-[65px] z-20 grid gap-4 rounded-lg border border-slate-200 bg-slate-50/95 p-3 backdrop-blur md:grid-cols-6">
            <MetricCard label="Total segments" value={quality.total_segments ?? "-"} />
            <MetricCard label="Clusters" value={quality.cluster_count ?? "-"} tone="cyan" />
            <MetricCard label="Uncertain noise" value={quality.uncertain_noise_ratio != null ? `${(quality.uncertain_noise_ratio * 100).toFixed(2)}%` : "-"} detail="HDBSCAN noise" />
            <MetricCard label="Largest cluster" value={quality.largest_cluster_ratio != null ? `${(quality.largest_cluster_ratio * 100).toFixed(2)}%` : "-"} detail="Dataset share" />
            <MetricCard label="Embedding" value="VAE mu" detail={model.embedding_source || "encoder"} />
            <MetricCard label="Checkpoint" value={model.checkpoint_loaded ? "Loaded" : "Missing"} tone={model.checkpoint_loaded ? "green" : "amber"} />
          </div>
          <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
            <Panel title="Run Summary" eyebrow="Quality">
              <div className="grid gap-4 text-sm text-slate-600 md:grid-cols-2">
                <div>
                  <div className="font-semibold text-slate-950">Warnings</div>
                  <div className="mt-2">{quality.warning_flags?.length ? quality.warning_flags.join(", ") : "No warning flags"}</div>
                </div>
                <div>
                  <div className="font-semibold text-slate-950">Review guidance</div>
                  <div className="mt-2">Start with large clusters, then audit uncertain noise and smaller clusters for edge cases.</div>
                </div>
              </div>
            </Panel>
            <ModelInfoCard model={model} compact />
          </div>
          <div className="grid gap-6 lg:grid-cols-2">
            <ClusterPlot title="UMAP Clusters" src={results.plot_urls?.umap} caption="Two-dimensional view of VAE latent embeddings after PCA and UMAP." />
            <ClusterPlot title="Cluster Distribution" src={results.plot_urls?.cluster_distribution} caption="Cluster sizes sorted by segment count with deterministic tie ordering." />
          </div>
          <SpectrogramGrid src={results.plot_urls?.spectrogram_grid} />
          <ClusterCards clusters={results.cluster_summary} totalSegments={totalSegments} />
          <ResultDownloads downloads={results.download_urls} reports={results.report_urls} />
        </div>
      )}
    </main>
  );
}
