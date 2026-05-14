"use client";

import { useMemo, useState } from "react";
import { cx } from "./ui";

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return "";
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value >= 10 || index === 0 ? 0 : 1)} ${units[index]}`;
}

export default function UploadBox({ file, onFileChange, disabled }) {
  const [dragging, setDragging] = useState(false);
  const valid = useMemo(() => Boolean(file?.name?.toLowerCase().endsWith(".zip")), [file]);

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    if (disabled) return;
    onFileChange(event.dataTransfer.files?.[0] || null);
  }

  return (
    <label
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={cx(
        "block cursor-pointer rounded-lg border border-dashed p-8 text-center transition",
        dragging ? "border-cyan-400 bg-cyan-50" : "border-slate-300 bg-slate-50 hover:border-cyan-300 hover:bg-white",
        disabled && "cursor-not-allowed opacity-70"
      )}
    >
      <input
        type="file"
        accept=".zip,application/zip"
        className="sr-only"
        disabled={disabled}
        onChange={(event) => onFileChange(event.target.files?.[0] || null)}
      />
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-slate-950 text-sm font-semibold text-white">
        ZIP
      </span>
      <span className="mt-4 block text-base font-semibold text-slate-950">
        {file ? file.name : "Drop a ZIP audio dataset here"}
      </span>
      <span className="mt-2 block text-sm text-slate-500">WAV, MP3, FLAC, OGG, and M4A are supported inside the archive.</span>
      {file && (
        <span className={cx("mt-4 inline-flex rounded-full px-3 py-1 text-xs font-semibold", valid ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700")}>
          {valid ? `Ready to upload - ${formatBytes(file.size)}` : "Select a .zip file"}
        </span>
      )}
    </label>
  );
}
