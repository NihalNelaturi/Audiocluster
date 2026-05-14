import { staticUrl } from "@/lib/api";
import { Panel } from "./ui";

export default function ClusterPlot({ title, src, caption }) {
  if (!src) return null;
  return (
    <Panel title={title}>
      {caption && <p className="mb-4 text-sm text-slate-500">{caption}</p>}
      <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
        <img className="h-auto w-full object-contain" src={staticUrl(src)} alt={title} loading="lazy" />
      </div>
    </Panel>
  );
}
