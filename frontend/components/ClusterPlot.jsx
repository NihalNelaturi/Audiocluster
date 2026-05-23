"use client";

import { assetUrl } from "@/lib/api";

export default function ClusterPlot({ title, src }) {
  return (
    <div className="panel p-4">
      <div className="mb-3 font-semibold">{title}</div>
      {src ? (
        <img className="h-auto w-full rounded-md border border-slate-200 bg-white" src={assetUrl(src)} alt={title} />
      ) : (
        <div className="flex h-64 items-center justify-center rounded-md border border-slate-200 text-sm text-slate-500">Unavailable</div>
      )}
    </div>
  );
}
