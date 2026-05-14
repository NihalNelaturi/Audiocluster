"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import ModelInfoCard from "@/components/ModelInfoCard";
import UploadBox from "@/components/UploadBox";
import { MetricCard, Panel, StatusBadge } from "@/components/ui";
import { createJob, getModelInfo, processJob, uploadZip } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();
  const [model, setModel] = useState(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getModelInfo().then(setModel).catch((err) => setError(err.message));
  }, []);

  async function start() {
    if (!file) {
      setError("Choose a ZIP dataset first.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const job = await createJob();
      await uploadZip(job.job_id, file);
      await processJob(job.job_id);
      router.push(`/dashboard/${job.job_id}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-5 py-8">
      <header className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="mb-3 flex flex-wrap gap-2">
            <StatusBadge tone="cyan">Inference only</StatusBadge>
            <StatusBadge tone={model?.checkpoint_loaded ? "green" : "red"}>{model?.checkpoint_loaded ? "Model ready" : "Model missing"}</StatusBadge>
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950">Cluster unlabeled audio with your finalized VAE</h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
            Upload a ZIP dataset, extract VAE encoder embeddings, separate dense groups with UMAP and HDBSCAN, then download a review-ready clustered archive.
          </p>
        </div>
      </header>
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <Panel
          title="Upload Dataset"
          eyebrow="Step 1"
          action={<StatusBadge tone={file ? "green" : "slate"}>{file ? "File selected" : "Waiting"}</StatusBadge>}
        >
          <div>
            <UploadBox file={file} onFileChange={setFile} disabled={busy} />
          </div>
          <ErrorStatusBox error={error} />
          <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm text-slate-500">Maximum upload size is handled by the backend. Corrupt files are skipped and logged.</div>
            <button
              onClick={start}
              disabled={busy || !file}
              className="rounded-md bg-slate-950 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
            >
              {busy ? "Starting job..." : "Start clustering"}
            </button>
          </div>
        </Panel>
        <div className="grid gap-6">
          <ModelInfoCard model={model} compact />
          <div className="grid grid-cols-2 gap-3">
            <MetricCard label="Segment length" value="3 sec" detail="Mono WAV standardization" />
            <MetricCard label="Embedding" value="mu" detail="VAE encoder latent" tone="cyan" />
          </div>
        </div>
      </div>
    </main>
  );
}
