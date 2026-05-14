from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from app.pipeline.vae_embedder import get_model_info


def _umap_plot(labels: pd.DataFrame, viz_dir: Path) -> str:
    path = viz_dir / "umap_cluster_plot.png"
    plt.figure(figsize=(12, 7))
    for name, group in labels.groupby("cluster_name"):
        plt.scatter(group["umap_x"], group["umap_y"], s=16, alpha=0.8, label=name)
    plt.xlabel("UMAP-1")
    plt.ylabel("UMAP-2")
    plt.legend(markerscale=1.5, fontsize=7, loc="center left", bbox_to_anchor=(1.01, 0.5))
    plt.tight_layout(rect=(0, 0, 0.78, 1))
    plt.savefig(path, dpi=160)
    plt.close()
    return path.name


def _distribution_plot(labels: pd.DataFrame, viz_dir: Path) -> str:
    path = viz_dir / "cluster_distribution.png"
    counts = labels["cluster_name"].value_counts()
    selected_names = list(counts.head(25).index)
    if "uncertain_noise" in counts.index and "uncertain_noise" not in selected_names:
        selected_names = selected_names[:24] + ["uncertain_noise"]
    selected = counts.loc[selected_names]
    remaining = counts.drop(selected_names, errors="ignore")
    if not remaining.empty:
        selected.loc["other_small_clusters"] = int(remaining.sum())
    def cluster_sort_key(item: tuple[str, int]) -> tuple[int, int | float, str]:
        name, count = item
        if name.startswith("cluster_"):
            match = re.search(r"cluster_(\d+)", name)
            return (-int(count), int(match.group(1)) if match else 9999, name)
        if name == "uncertain_noise":
            return (-int(count), float("inf"), name)
        return (-int(count), float("inf"), name)

    ordered_items = sorted(selected.items(), key=cluster_sort_key)
    names = [name for name, _ in ordered_items]
    values = [int(value) for _, value in ordered_items]

    fig, ax = plt.subplots(figsize=(11, max(5, 0.32 * len(names))))
    ax.barh(names, values)
    ax.invert_yaxis()
    ax.set_xlabel("Segments")
    ax.set_ylabel("Cluster")
    plt.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close()
    return path.name


def _spectrogram_grid(spectrogram_index: pd.DataFrame, viz_dir: Path) -> str | None:
    if spectrogram_index.empty:
        return None
    path = viz_dir / "spectrogram_grid.png"
    df = spectrogram_index[spectrogram_index.get("status", "") == "valid"].head(16)
    if df.empty:
        return None
    cols = min(4, len(df))
    rows = (len(df) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(3.1 * cols, 2.6 * rows))
    axes = np.array(axes).reshape(-1)
    for ax in axes:
        ax.axis("off")
    for ax, (_, row) in zip(axes, df.iterrows()):
        ax.imshow(np.load(row["spectrogram_file"]), origin="lower", aspect="auto", cmap="magma")
        ax.set_title(str(row["segment_id"]), fontsize=8)
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path.name


def generate_reports(job_dir: Path, config: dict) -> dict:
    metadata_dir = job_dir / "metadata"
    viz_dir = job_dir / "visualizations"
    report_dir = job_dir / "report"
    viz_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    labels = pd.read_csv(metadata_dir / "final_cluster_labels.csv")
    spectrogram_index = pd.read_csv(metadata_dir / "spectrogram_index.csv")
    diagnostics = json.loads((metadata_dir / "cluster_diagnostics.json").read_text(encoding="utf-8"))
    embedding = json.loads((metadata_dir / "embedding_metadata.json").read_text(encoding="utf-8"))
    model_info = get_model_info(config)

    plots = {
        "umap_cluster_plot": _umap_plot(labels, viz_dir),
        "cluster_distribution": _distribution_plot(labels, viz_dir),
        "spectrogram_grid": _spectrogram_grid(spectrogram_index, viz_dir),
    }
    warnings = []
    cluster_count = int(diagnostics["cluster_count_after_merge"])
    total = int(diagnostics["total_segments"])
    noise_ratio = float(diagnostics["uncertain_noise_ratio"])
    largest_ratio = float(diagnostics["largest_cluster_ratio"])
    if cluster_count > 40:
        warnings.append("too_many_clusters")
    if cluster_count < 5 and total > 500:
        warnings.append("too_few_clusters")
    if noise_ratio > 0.20:
        warnings.append("high_uncertain_noise")
    if largest_ratio > 0.50:
        warnings.append("dominant_cluster")
    quality = {
        "config_name": config.get("experiment", {}).get("config_name", "unknown"),
        "total_segments": total,
        "cluster_count": cluster_count,
        "uncertain_noise_count": int(diagnostics["uncertain_noise_count"]),
        "uncertain_noise_ratio": noise_ratio,
        "largest_cluster_ratio": largest_ratio,
        "reconstruction_final_loss": None,
        "kl_final_loss": None,
        "embedding_dim": int(embedding["embedding_dim"]),
        "warning_flags": warnings,
    }
    (metadata_dir / "experiment_quality_summary.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")

    cluster_lines = "\n".join(f"- {k}: {v}" for k, v in diagnostics["cluster_counts"].items())
    (report_dir / "dataset_readme.md").write_text(
        f"""# AudioCluster VAE Output

This dataset was clustered using VAE encoder embeddings and unsupervised PCA -> UMAP -> HDBSCAN.

## Cluster Counts

{cluster_lines}

`uncertain_noise` contains segments not confidently assigned to a dense cluster.
""",
        encoding="utf-8",
    )
    table = labels[["segment_id", "cluster_name", "umap_x", "umap_y", "segment_file"]].head(500).to_html(index=False)
    (report_dir / "dataset_separation_report.html").write_text(
        f"""<!doctype html><html><head><meta charset="utf-8"><title>AudioCluster VAE Report</title>
<style>body{{font-family:Arial,sans-serif;margin:32px;color:#202124}}img{{max-width:960px;width:100%;border:1px solid #ddd;margin:12px 0 28px}}table{{border-collapse:collapse;width:100%;font-size:12px}}td,th{{border:1px solid #ddd;padding:6px;text-align:left}}th{{background:#f3f4f6}}</style></head>
<body><h1>AudioCluster VAE Report</h1><p>Embedding source: {model_info["embedding_source"]}. Device: {model_info["device"]}.</p>
<h2>UMAP</h2><img src="../visualizations/umap_cluster_plot.png"><h2>Cluster Distribution</h2><img src="../visualizations/cluster_distribution.png"><h2>Spectrogram Samples</h2><img src="../visualizations/spectrogram_grid.png"><h2>Preview</h2>{table}</body></html>""",
        encoding="utf-8",
    )
    return {"plots": plots, "quality": quality}
