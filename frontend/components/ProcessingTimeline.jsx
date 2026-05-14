const stages = [
  "created",
  "uploaded",
  "scanning",
  "standardizing",
  "segmenting",
  "extracting_spectrograms",
  "generating_vae_embeddings",
  "reducing_dimensions",
  "clustering",
  "generating_report",
  "exporting",
  "completed"
];

function stageLabel(stage) {
  return stage.replaceAll("_", " ");
}

export default function ProcessingTimeline({ status }) {
  const current = status?.stage || "created";
  const currentIndex = stages.indexOf(current);
  const progress = status?.progress ?? 0;
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-cyan-700">Pipeline</p>
          <h2 className="mt-1 text-base font-semibold text-slate-950">Processing Timeline</h2>
        </div>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-semibold text-slate-700">{progress}%</span>
      </div>
      <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="text-sm text-slate-500">Current stage</div>
            <div className="mt-1 text-xl font-semibold capitalize text-slate-950">{stageLabel(current)}</div>
          </div>
          <div className="hidden text-right text-sm text-slate-500 sm:block">
            Job status
            <div className="mt-1 font-semibold capitalize text-slate-900">{status?.status || "created"}</div>
          </div>
        </div>
        <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-200">
          <div className="h-2 rounded-full bg-cyan-600 transition-all" style={{ width: `${progress}%` }} />
        </div>
      </div>
      <ol className="mt-5 grid gap-3 text-sm md:grid-cols-3">
        {stages.map((stage, index) => {
          const done = currentIndex >= index || current === "completed";
          const active = stage === current;
          return (
            <li key={stage} className={`flex items-center gap-3 rounded-md border px-3 py-2 ${active ? "border-cyan-300 bg-cyan-50" : "border-slate-200 bg-white"}`}>
              <span className={`h-2.5 w-2.5 rounded-full ${done ? "bg-cyan-600" : "bg-slate-300"}`} />
              <span className={done ? "font-medium capitalize text-slate-900" : "capitalize text-slate-500"}>{stageLabel(stage)}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
