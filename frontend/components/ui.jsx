export function cx(...classes) {
  return classes.filter(Boolean).join(" ");
}

export function Panel({ title, eyebrow, action, children, className = "" }) {
  return (
    <section className={cx("rounded-lg border border-slate-200 bg-white shadow-sm", className)}>
      {(title || eyebrow || action) && (
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 px-5 py-4">
          <div>
            {eyebrow && <p className="text-xs font-semibold uppercase tracking-wide text-cyan-700">{eyebrow}</p>}
            {title && <h2 className="mt-1 text-base font-semibold text-slate-950">{title}</h2>}
          </div>
          {action}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

export function MetricCard({ label, value, detail, tone = "default" }) {
  const tones = {
    default: "border-slate-200 bg-white",
    cyan: "border-cyan-200 bg-cyan-50",
    amber: "border-amber-200 bg-amber-50",
    green: "border-emerald-200 bg-emerald-50"
  };
  return (
    <div className={cx("rounded-lg border p-4 shadow-sm", tones[tone] || tones.default)}>
      <div className="text-sm font-medium text-slate-600">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-slate-950">{value}</div>
      {detail && <div className="mt-1 text-xs text-slate-500">{detail}</div>}
    </div>
  );
}

export function StatusBadge({ children, tone = "slate" }) {
  const tones = {
    slate: "bg-slate-100 text-slate-700 ring-slate-200",
    green: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    amber: "bg-amber-50 text-amber-700 ring-amber-200",
    red: "bg-red-50 text-red-700 ring-red-200",
    cyan: "bg-cyan-50 text-cyan-700 ring-cyan-200"
  };
  return (
    <span className={cx("inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ring-1", tones[tone])}>
      {children}
    </span>
  );
}

export function EmptyState({ title, detail }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
      <div className="text-sm font-semibold text-slate-800">{title}</div>
      {detail && <div className="mt-1 text-sm text-slate-500">{detail}</div>}
    </div>
  );
}
