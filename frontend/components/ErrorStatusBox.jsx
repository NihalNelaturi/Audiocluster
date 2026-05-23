"use client";

import { AlertTriangle } from "lucide-react";

export default function ErrorStatusBox({ message }) {
  if (!message) return null;
  return (
    <div className="glass-panel flex items-start gap-3 border-[var(--danger)] bg-[var(--danger)]/10 p-4 text-[var(--danger)] animate-fade-in shadow-[0_0_15px_rgba(239,68,68,0.2)]">
      <AlertTriangle size={20} aria-hidden="true" className="shrink-0 mt-0.5" />
      <div>
        <div className="font-heading font-semibold">Processing error</div>
        <div className="mt-1 text-sm opacity-90">{message}</div>
      </div>
    </div>
  );
}
