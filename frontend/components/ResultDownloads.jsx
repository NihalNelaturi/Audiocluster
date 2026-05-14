import { staticUrl } from "@/lib/api";
import { Panel } from "./ui";

function DownloadGroup({ title, links }) {
  return (
    <div>
      <h3 className="text-sm font-semibold text-slate-950">{title}</h3>
      <div className="mt-3 grid gap-2">
        {links.filter(([, href]) => href).map(([label, href]) => (
          <a
            key={label}
            className="flex items-center justify-between rounded-md border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-cyan-300 hover:text-slate-950"
            href={staticUrl(href)}
          >
            <span>{label}</span>
            <span className="text-xs text-slate-400">Download</span>
          </a>
        ))}
      </div>
    </div>
  );
}

export default function ResultDownloads({ downloads = {}, reports = {} }) {
  return (
    <Panel title="Downloads" eyebrow="Artifacts">
      <div className="grid gap-6 md:grid-cols-3">
        <DownloadGroup title="Dataset" links={[["Separated ZIP", downloads.zip]]} />
        <DownloadGroup title="Metadata" links={[["Cluster Summary", downloads.cluster_summary], ["Final Labels", downloads.final_labels]]} />
        <DownloadGroup title="Reports" links={[["HTML Report", reports.html], ["Dataset README", reports.readme]]} />
      </div>
    </Panel>
  );
}
