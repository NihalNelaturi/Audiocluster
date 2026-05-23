"use client";

import { CheckCircle2, Circle, Loader2 } from "lucide-react";

const STAGES = [
  "created",
  "uploaded",
  "scanning",
  "standardizing",
  "segmenting",
  "extracting_spectrograms",
  "generating_embeddings",
  "reducing_dimensions",
  "clustering",
  "exporting",
  "generating_report",
  "completed",
];

const LABELS = {
  created: "Created",
  uploaded: "Uploaded",
  scanning: "Scanning",
  standardizing: "Standardizing",
  segmenting: "Segmenting",
  extracting_spectrograms: "Spectrograms",
  generating_embeddings: "Embeddings",
  reducing_dimensions: "Reduction",
  clustering: "Clustering",
  exporting: "Export",
  generating_report: "Report",
  completed: "Completed",
};

export default function ProcessingTimeline({ stage }) {
  const activeIndex = Math.max(0, STAGES.indexOf(stage));
  return (
    <div className="panel p-5">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {STAGES.map((item, index) => {
          const done = index < activeIndex || stage === "completed";
          const active = index === activeIndex && stage !== "completed";
          return (
            <div key={item} className="flex items-center gap-3 rounded-md border border-slate-200 px-3 py-2">
              {done ? (
                <CheckCircle2 className="text-emerald-700" size={18} aria-hidden="true" />
              ) : active ? (
                <Loader2 className="animate-spin text-blue-700" size={18} aria-hidden="true" />
              ) : (
                <Circle className="text-slate-400" size={18} aria-hidden="true" />
              )}
              <span className="text-sm font-medium">{LABELS[item]}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
