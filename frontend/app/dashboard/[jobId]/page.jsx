"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import ErrorStatusBox from "@/components/ErrorStatusBox";
import ProcessingTimeline from "@/components/ProcessingTimeline";
import { MetricCard, Panel, StatusBadge } from "@/components/ui";
import { getJobStatus } from "@/lib/api";

export default function DashboardPage() {
  const { jobId } = useParams();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function poll() {
      try {
        const next = await getJobStatus(jobId);
        if (!active) return;
        setStatus(next);
        if (!["completed", "failed"].includes(next.status)) {
          setTimeout(poll, 1500);
        }
      } catch (err) {
        if (active) setError(err.message);
      }
    }
    poll();
    return () => {
      active = false;
    };
  }, [jobId]);

  const isCompleted = status?.status === "completed";
  const isFailed = status?.status === "failed";

  return (
    <main className="mx-auto max-w-6xl px-5 py-8">
      <header className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="mb-3">
            <StatusBadge tone={isCompleted ? "green" : isFailed ? "red" : "cyan"}>{status?.status || "Loading"}</StatusBadge>
          </div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-950">Processing Console</h1>
          <p className="mt-2 text-sm text-slate-600">Job {jobId}</p>
        </div>
        {isCompleted && (
          <Link className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white" href={`/results/${jobId}`}>
            View Results
          </Link>
        )}
      </header>
      <ErrorStatusBox error={error || status?.error} />
      <div className="mb-6 grid gap-4 md:grid-cols-3">
        <MetricCard label="Progress" value={`${status?.progress ?? 0}%`} detail="Auto-refreshing status" tone={isCompleted ? "green" : "cyan"} />
        <MetricCard label="Current stage" value={status?.stage?.replaceAll("_", " ") || "loading"} detail="Pipeline step" />
        <MetricCard label="Job state" value={status?.status || "loading"} detail={status?.updated_at ? "Updated recently" : "Waiting"} />
      </div>
      <ProcessingTimeline status={status} />
      {isCompleted && (
        <Panel className="mt-6" title="Ready for review" eyebrow="Completed">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-slate-600">The clustered dataset, plots, metadata, and HTML report are ready.</p>
            <Link className="rounded-md bg-slate-950 px-4 py-2 text-sm font-semibold text-white" href={`/results/${jobId}`}>
              Open results
            </Link>
          </div>
        </Panel>
      )}
    </main>
  );
}
