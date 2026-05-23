"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, RefreshCw } from "lucide-react";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import ProcessingTimeline from "@/components/ProcessingTimeline";
import { getJobStatus } from "@/lib/api";

export default function DashboardPage() {
  const params = useParams();
  const jobId = params.jobId;
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function poll() {
      try {
        const data = await getJobStatus(jobId);
        if (!cancelled) {
          setStatus(data);
          setError(data.error || "");
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    }
    poll();
    const timer = setInterval(poll, 2500);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [jobId]);

  const progress = status?.progress ?? 0;
  const stage = status?.stage || "created";

  return (
    <main className="app-shell">
      <div className="page animate-fade-in">
        <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-heading text-3xl font-bold text-foreground">Processing Dashboard</h1>
            <p className="metric mt-2 text-sm text-[var(--accent)]">Job {jobId}</p>
          </div>
          {status?.status === "completed" && (
            <Link className="btn btn-primary" href={`/results/${jobId}`}>
              Results
              <ArrowRight size={17} aria-hidden="true" />
            </Link>
          )}
        </header>

        <section className="glass-panel mb-6 p-6 animate-fade-in stagger-1">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-sm font-medium text-muted uppercase tracking-wider">Current stage</div>
              <div className="mt-1 font-heading text-2xl font-bold text-foreground capitalize">{stage}</div>
            </div>
            <div className="metric text-4xl font-bold text-[var(--accent)]">{progress}%</div>
          </div>
          <div className="mt-6 h-3 overflow-hidden rounded-full bg-[var(--border)]">
            <div className="h-full bg-[var(--accent)] transition-all duration-300 shadow-[0_0_10px_var(--accent)]" style={{ width: `${progress}%` }} />
          </div>
          <div className="mt-4 flex items-center gap-2 text-sm text-muted">
            <RefreshCw size={15} className={status?.status === "completed" || status?.status === "failed" ? "" : "animate-spin text-[var(--accent)]"} aria-hidden="true" />
            <span className="uppercase tracking-wider">{status?.status || "loading"}</span>
          </div>
        </section>

        <div className="mb-6 animate-fade-in stagger-2">
          <ErrorStatusBox message={error} />
        </div>
        
        <div className="animate-fade-in stagger-3">
           <ProcessingTimeline stage={stage} />
        </div>
      </div>
    </main>
  );
}
