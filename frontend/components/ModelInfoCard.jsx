import { Panel, StatusBadge } from "./ui";

export default function ModelInfoCard({ model, compact = false }) {
  const items = [
    ["Model", model?.model_type || "Convolutional VAE"],
    ["Checkpoint", model?.checkpoint_loaded ? "Loaded" : "Missing"],
    ["Latent dim", model?.latent_dim ?? "-"],
    ["Embedding", model?.embedding_source || "VAE encoder"],
    ["Device", model?.device || "-"],
    ["Config", model?.config_name || "-"]
  ];

  return (
    <Panel
      title="Model Status"
      eyebrow="Inference"
      action={
        <StatusBadge tone={model?.checkpoint_loaded ? "green" : "red"}>
          {model?.checkpoint_loaded ? "Ready" : "Missing"}
        </StatusBadge>
      }
    >
      <dl className={compact ? "grid gap-3 text-sm" : "grid grid-cols-2 gap-4 text-sm"}>
        {items.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-slate-500">{label}</dt>
            <dd className="mt-1 truncate font-semibold text-slate-950" title={String(value)}>
              {value}
            </dd>
          </div>
        ))}
      </dl>
    </Panel>
  );
}
