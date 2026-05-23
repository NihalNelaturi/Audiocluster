"use client";

import { Download, FileText, Table } from "lucide-react";
import { assetUrl, downloadResult } from "@/lib/api";

export default function ResultDownloads({ jobId, downloads }) {
  return (
    <div className="glass-panel p-6">
      <div className="mb-4 font-heading text-lg font-semibold text-foreground">Downloads</div>
      <div className="flex flex-wrap gap-4">
        <button className="btn btn-primary" type="button" onClick={() => downloadResult(jobId)}>
          <Download size={18} aria-hidden="true" />
          Dataset ZIP
        </button>
        <a className="btn btn-secondary" href={assetUrl(downloads?.cluster_summary)} download>
          <Table size={18} aria-hidden="true" />
          Cluster summary
        </a>
        <a className="btn btn-secondary" href={assetUrl(downloads?.report_html)} target="_blank" rel="noreferrer">
          <FileText size={18} aria-hidden="true" />
          HTML report
        </a>
      </div>
    </div>
  );
}
