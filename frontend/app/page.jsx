"use client";

import { useRouter } from "next/navigation";
import { Boxes, HardDrive, Workflow } from "lucide-react";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import UploadBox from "@/components/UploadBox";
import { useState } from "react";

export default function HomePage() {
  const router = useRouter();
  const [error, setError] = useState("");

  return (
    <main className="app-shell">
      <div className="page animate-fade-in">
        <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-heading text-4xl font-bold tracking-tight text-foreground">AudioCluster Studio</h1>
            <p className="mt-2 max-w-3xl text-muted text-lg">
              Local unsupervised audio dataset separation using spectrogram features, fallback deep embeddings, PCA, UMAP, and HDBSCAN.
            </p>
          </div>
          <div className="metric rounded-md border border-[var(--border)] bg-panel px-3 py-2 text-[var(--accent)] shadow-[0_0_10px_var(--accent-glow)]">Phase 1 Local</div>
        </header>

        <div className="mb-8 grid gap-6 md:grid-cols-3">
          <div className="glass-panel interactive p-6 animate-fade-in stagger-1">
            <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--accent-glow)] text-[var(--accent)] border border-[var(--accent-glow)]">
               <HardDrive size={24} aria-hidden="true" />
            </div>
            <div className="font-heading text-xl font-semibold text-foreground">ZIP upload</div>
            <div className="mt-2 text-sm text-muted">Chunked local upload with a 2GB limit.</div>
          </div>
          <div className="glass-panel interactive p-6 animate-fade-in stagger-2">
            <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--accent-glow)] text-[var(--accent)] border border-[var(--accent-glow)]">
               <Workflow size={24} aria-hidden="true" />
            </div>
            <div className="font-heading text-xl font-semibold text-foreground">Audio pipeline</div>
            <div className="mt-2 text-sm text-muted">22.05 kHz mono WAV, 3-second segments.</div>
          </div>
          <div className="glass-panel interactive p-6 animate-fade-in stagger-3">
            <div className="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--accent-glow)] text-[var(--accent)] border border-[var(--accent-glow)]">
               <Boxes size={24} aria-hidden="true" />
            </div>
            <div className="font-heading text-xl font-semibold text-foreground">Clean export</div>
            <div className="mt-2 text-sm text-muted">Cluster folders, metadata, plots, report, and ZIP.</div>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-[1fr_320px] animate-fade-in stagger-3">
          <div>
            <UploadBox onError={setError} onStarted={(jobId) => router.push(`/dashboard/${jobId}`)} />
            <div className="mt-4">
              <ErrorStatusBox message={error} />
            </div>
          </div>
          <aside className="glass-panel p-6">
            <div className="font-heading text-lg font-semibold text-foreground">Pipeline</div>
            <ol className="mt-4 space-y-3 text-sm text-muted">
              {[
                "Scan inventory",
                "Standardize audio",
                "Segment clips",
                "Extract log-mel features",
                "Generate embeddings",
                "Reduce and cluster",
                "Export reports"
              ].map((step, i) => (
                <li key={i} className="flex items-center gap-3">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[var(--accent-glow)] text-black font-bold text-xs border border-[var(--accent-glow)]">
                    {i + 1}
                  </span> 
                  {step}
                </li>
              ))}
            </ol>
          </aside>
        </div>
      </div>
    </main>
  );
}
