"use client";

import { useMemo, useState } from "react";
import { EmptyState, Panel, StatusBadge, cx } from "./ui";

function clusterNumber(name) {
  const match = String(name).match(/cluster_(\d+)/);
  return match ? Number(match[1]) : Number.POSITIVE_INFINITY;
}

export default function ClusterCards({ clusters = [], totalSegments = 0 }) {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState("all");
  const [selected, setSelected] = useState("");

  const sorted = useMemo(() => {
    return [...clusters].sort((a, b) => {
      if (b.segment_count !== a.segment_count) return b.segment_count - a.segment_count;
      return clusterNumber(a.cluster_name) - clusterNumber(b.cluster_name);
    });
  }, [clusters]);

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return sorted.filter((cluster) => {
      const name = cluster.cluster_name.toLowerCase();
      if (mode === "noise" && name !== "uncertain_noise") return false;
      if (mode === "clusters" && name === "uncertain_noise") return false;
      return !normalized || name.includes(normalized);
    });
  }, [mode, query, sorted]);

  const active = filtered.find((cluster) => cluster.cluster_name === selected) || filtered[0];
  const activeShare = active && totalSegments ? ((active.segment_count / totalSegments) * 100).toFixed(2) : null;

  return (
    <Panel
      title="Cluster Review"
      eyebrow="Manual inspection"
      action={<StatusBadge tone="slate">{filtered.length} shown</StatusBadge>}
    >
      <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
        <aside className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <div className="text-sm font-semibold text-slate-950">Selected cluster</div>
          {active ? (
            <div className="mt-4">
              <div className="text-2xl font-semibold text-slate-950">{active.cluster_name}</div>
              <div className="mt-2 text-sm text-slate-500">{active.segment_count} segments</div>
              {activeShare && <div className="mt-1 text-sm text-slate-500">{activeShare}% of dataset</div>}
              <div className="mt-4 rounded-md bg-white p-3 text-sm text-slate-600">
                Use this panel to compare cluster size, identify outliers, and decide which folders need manual listening.
              </div>
            </div>
          ) : (
            <EmptyState title="No cluster selected" detail="Adjust the filters to show clusters." />
          )}
        </aside>
        <div>
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search cluster_00 or uncertain_noise"
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm outline-none ring-cyan-500 focus:ring-2 md:max-w-sm"
            />
            <div className="flex rounded-md border border-slate-200 bg-white p-1">
              {[
                ["all", "All"],
                ["clusters", "Clusters"],
                ["noise", "Noise"]
              ].map(([value, label]) => (
                <button
                  key={value}
                  onClick={() => setMode(value)}
                  className={cx(
                    "rounded px-3 py-1.5 text-sm font-medium",
                    mode === value ? "bg-slate-950 text-white" : "text-slate-600 hover:bg-slate-50"
                  )}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">
            {filtered.map((cluster) => {
              const isActive = (selected || active?.cluster_name) === cluster.cluster_name;
              const share = totalSegments ? ((cluster.segment_count / totalSegments) * 100).toFixed(1) : null;
              return (
                <button
                  key={cluster.cluster_name}
                  onClick={() => setSelected(cluster.cluster_name)}
                  className={cx(
                    "rounded-lg border p-3 text-left transition",
                    isActive ? "border-cyan-400 bg-cyan-50 shadow-sm" : "border-slate-200 bg-white hover:border-cyan-300"
                  )}
                >
                  <div className="truncate text-sm font-semibold text-slate-950">{cluster.cluster_name}</div>
                  <div className="mt-2 text-2xl font-semibold text-slate-950">{cluster.segment_count}</div>
                  <div className="mt-1 text-xs text-slate-500">{share ? `${share}% of dataset` : "segments"}</div>
                </button>
              );
            })}
          </div>
          {filtered.length === 0 && <div className="mt-4"><EmptyState title="No clusters match" detail="Try a different search or filter." /></div>}
        </div>
      </div>
    </Panel>
  );
}
