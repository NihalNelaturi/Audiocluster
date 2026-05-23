"use client";

import { useRef, useState } from "react";
import { Upload, Play, FileArchive, X } from "lucide-react";
import { createJob, startProcessing, uploadDataset } from "@/lib/api";

export default function UploadBox({ onStarted, onError }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);

  function acceptFile(selected) {
    if (!selected) return;
    if (!selected.name.toLowerCase().endsWith(".zip")) {
      onError("Please select a ZIP file.");
      return;
    }
    setFile(selected);
    setProgress(0);
    onError("");
  }

  async function handleStart() {
    if (!file) {
      onError("Choose a ZIP file before starting.");
      return;
    }
    setBusy(true);
    onError("");
    try {
      const job = await createJob();
      await uploadDataset(job.job_id, file, setProgress);
      await startProcessing(job.job_id);
      onStarted(job.job_id);
    } catch (error) {
      onError(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="glass-panel p-6">
      <div
        className={`flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition-all duration-200 ${
          dragging ? "border-[var(--accent)] bg-[var(--accent-glow)] scale-[1.02]" : "border-[var(--border)] bg-transparent hover:border-[var(--accent)] hover:bg-[var(--accent-glow)]"
        }`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          acceptFile(event.dataTransfer.files?.[0]);
        }}
      >
        <input
          ref={inputRef}
          className="hidden"
          type="file"
          accept=".zip"
          onChange={(event) => acceptFile(event.target.files?.[0])}
        />
        <Upload size={38} className="text-[var(--accent)] mb-2" aria-hidden="true" />
        <div className="mt-3 font-heading text-lg font-semibold text-foreground">Upload raw audio ZIP</div>
        <div className="mt-2 max-w-xl text-sm text-muted">Supported audio inside ZIP: WAV, MP3, FLAC, OGG, M4A.</div>
      </div>

      {file && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--border)] bg-panel p-3 animate-fade-in">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--accent-glow)] text-[var(--accent)]">
               <FileArchive size={20} aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <div className="truncate font-semibold text-foreground">{file.name}</div>
              <div className="metric text-xs text-muted">{(file.size / (1024 * 1024)).toFixed(2)} MB</div>
            </div>
          </div>
          <button className="btn btn-secondary" type="button" onClick={() => setFile(null)} disabled={busy} title="Remove file">
            <X size={16} aria-hidden="true" />
          </button>
        </div>
      )}

      {busy && (
        <div className="mt-5 animate-fade-in">
          <div className="h-2 overflow-hidden rounded-full bg-[var(--border)]">
            <div className="h-full bg-[var(--accent)] transition-all duration-300 shadow-[0_0_10px_var(--accent)]" style={{ width: `${progress}%` }} />
          </div>
          <div className="mt-2 text-right text-sm text-muted font-mono">{progress}%</div>
        </div>
      )}

      <div className="mt-6 flex justify-end">
        <button className="btn btn-primary text-black" type="button" onClick={handleStart} disabled={!file || busy}>
          <Play size={17} aria-hidden="true" />
          Start processing
        </button>
      </div>
    </div>
  );
}
