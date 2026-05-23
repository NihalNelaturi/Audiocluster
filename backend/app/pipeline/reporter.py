from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from app.config import SAMPLE_RATE
from app.pipeline.spectrograms import log_mel_spectrogram
from app.utils.audio_utils import load_audio

TOP_DISTRIBUTION_CLUSTERS = 20
UMAP_LEGEND_HIDE_THRESHOLD = 20


def generate_reports(job_dir: Path) -> dict:
    metadata_dir = job_dir / "metadata"
    visualizations_dir = job_dir / "visualizations"
    report_dir = job_dir / "report"
    segments_dir = job_dir / "segments"
    visualizations_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    labels = _read_csv(metadata_dir / "final_cluster_labels.csv")
    mapping = _read_csv(metadata_dir / "segment_mapping.csv")
    coords = _read_csv(metadata_dir / "umap_coordinates.csv")
    inventory = _read_csv(metadata_dir / "audio_inventory.csv")
    refinement = _read_csv(metadata_dir / "refinement_summary.csv")

    merged = labels.merge(mapping, on="segment_id", how="left") if not labels.empty and not mapping.empty else pd.DataFrame()
    summary = _cluster_summary(merged)
    summary.to_csv(metadata_dir / "cluster_summary.csv", index=False)

    _plot_umap(coords, labels, visualizations_dir / "umap_cluster_plot.png")
    _plot_interactive_umap(coords, labels, visualizations_dir / "umap_cluster_plot_interactive.html")
    _plot_distribution(labels, visualizations_dir / "cluster_distribution.png")
    _plot_spectrogram_grid(segments_dir, merged, visualizations_dir / "spectrogram_grid.png")
    _plot_quality(inventory, visualizations_dir / "audio_quality_charts.png")
    _write_readme(report_dir / "dataset_readme.md", summary, len(mapping), len(inventory), refinement)
    _write_html_report(report_dir / "dataset_separation_report.html", summary, len(mapping), len(inventory), refinement)

    return {
        "cluster_count": int(summary[summary["cluster_name"] != "uncertain_noise"].shape[0]) if not summary.empty else 0,
        "segment_count": int(len(mapping)),
    }


def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def _cluster_summary(merged: pd.DataFrame) -> pd.DataFrame:
    if merged.empty:
        return pd.DataFrame(
            columns=["cluster_name", "number_of_segments", "average_duration", "average_rms_energy", "representative_files", "quality_notes"]
        )
    rows = []
    for cluster_name, group in merged.groupby("cluster_name"):
        representatives = ", ".join(group["segment_file"].dropna().head(5).astype(str).tolist())
        avg_rms = float(group["rms_energy"].mean()) if "rms_energy" in group else 0.0
        quality = "Review manually" if cluster_name == "uncertain_noise" else "Usable cluster"
        if avg_rms < 0.005:
            quality = "Low energy; review manually"
        rows.append(
            {
                "cluster_name": cluster_name,
                "number_of_segments": int(len(group)),
                "average_duration": float(group["duration"].mean()) if "duration" in group else 0.0,
                "average_rms_energy": avg_rms,
                "representative_files": representatives,
                "quality_notes": quality,
            }
        )
    return pd.DataFrame(rows).sort_values(["number_of_segments", "cluster_name"], ascending=[False, True])


def _plot_umap(coords: pd.DataFrame, labels: pd.DataFrame, path: Path) -> None:
    plt.figure(figsize=(8, 6))
    if not coords.empty and not labels.empty:
        plot_df = coords.merge(labels, on="segment_id", how="left")
        counts = plot_df["cluster_name"].value_counts()
        cluster_count = int(counts[counts.index != "uncertain_noise"].shape[0])
        hide_legend = cluster_count > UMAP_LEGEND_HIDE_THRESHOLD

        for cluster_name, group in plot_df.groupby("cluster_name"):
            plt.scatter(
                group["x"],
                group["y"],
                label=None if hide_legend else cluster_name,
                s=24 if hide_legend else 34,
                alpha=0.74 if hide_legend else 0.84,
            )
        if not hide_legend:
            plt.legend(loc="best", fontsize=7, frameon=True)
    plt.title("UMAP Cluster Plot")
    plt.xlabel("UMAP-1")
    plt.ylabel("UMAP-2")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def _plot_interactive_umap(coords: pd.DataFrame, labels: pd.DataFrame, path: Path) -> None:
    if coords.empty or labels.empty:
        path.write_text("<!doctype html><html><body><p>No UMAP coordinates available.</p></body></html>", encoding="utf-8")
        return
    try:
        import plotly.express as px

        plot_df = coords.merge(labels, on="segment_id", how="left")
        fig = px.scatter(
            plot_df,
            x="x",
            y="y",
            color="cluster_name",
            hover_data=["segment_id", "cluster_name"],
            title="Interactive UMAP Cluster Plot",
            render_mode="webgl" if len(plot_df) > 2000 else "auto",
        )
        fig.update_traces(marker={"size": 6, "opacity": 0.78})
        fig.update_layout(legend_title_text="Cluster", margin={"l": 40, "r": 20, "t": 60, "b": 40})
        fig.write_html(path, include_plotlyjs="cdn", full_html=True)
    except Exception as exc:
        path.write_text(f"<!doctype html><html><body><p>Interactive UMAP unavailable: {exc}</p></body></html>", encoding="utf-8")


def _plot_distribution(labels: pd.DataFrame, path: Path) -> None:
    plt.figure(figsize=(9, 7))
    if not labels.empty:
        counts = labels["cluster_name"].value_counts()
        top_counts = counts.head(TOP_DISTRIBUTION_CLUSTERS)
        remainder = counts.iloc[TOP_DISTRIBUTION_CLUSTERS:].sum()
        if remainder > 0:
            top_counts.loc["other_small_clusters"] = int(remainder)
        top_counts = top_counts.sort_values(ascending=True)
        colors = ["#64748b" if name == "other_small_clusters" else "#2563eb" for name in top_counts.index]
        plt.barh(top_counts.index, top_counts.values, color=colors)
        plt.xlabel("Segments")
    plt.title("Cluster Distribution")
    plt.ylabel("Cluster")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def _plot_spectrogram_grid(segments_dir: Path, merged: pd.DataFrame, path: Path) -> None:
    samples = _representative_spectrogram_samples(merged)
    fig, axes = plt.subplots(3, 3, figsize=(10, 8))
    for ax in axes.flat:
        ax.axis("off")
    for ax, (_, row) in zip(axes.flat, samples.iterrows()):
        try:
            audio, _ = load_audio(segments_dir / row["segment_file"], sr=SAMPLE_RATE)
            feature = log_mel_spectrogram(audio, SAMPLE_RATE)
            ax.imshow(feature, aspect="auto", origin="lower", cmap="magma")
            ax.set_title(f"{row['cluster_name']} / {row['segment_id']}", fontsize=8)
            ax.axis("on")
        except Exception:
            ax.set_title("unavailable", fontsize=8)
    fig.suptitle("Representative Spectrograms")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def _representative_spectrogram_samples(merged: pd.DataFrame) -> pd.DataFrame:
    if merged.empty:
        return pd.DataFrame()
    candidates = merged.dropna(subset=["segment_file"]).copy()
    if candidates.empty:
        return candidates
    if "duration" in candidates:
        candidates = candidates[candidates["duration"] >= 2.9]
    if "silence_ratio" in candidates:
        candidates = candidates[candidates["silence_ratio"] < 0.85]
    if "rms_energy" in candidates:
        candidates = candidates[candidates["rms_energy"] >= 0.005]
    if candidates.empty:
        candidates = merged.dropna(subset=["segment_file"]).copy()

    representatives = []
    sort_columns = [column for column in ["rms_energy", "duration"] if column in candidates.columns]
    for _, group in candidates.groupby("cluster_name", sort=False):
        ranked = group.sort_values(sort_columns, ascending=[False] * len(sort_columns)) if sort_columns else group
        representatives.append(ranked.head(1))
    samples = pd.concat(representatives) if representatives else candidates
    if len(samples) < 9:
        remaining = candidates[~candidates["segment_id"].isin(samples["segment_id"])]
        if not remaining.empty:
            ranked_remaining = remaining.sort_values(sort_columns, ascending=[False] * len(sort_columns)) if sort_columns else remaining
            samples = pd.concat([samples, ranked_remaining.head(9 - len(samples))])
    return samples.head(9)


def _plot_quality(inventory: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    if not inventory.empty:
        axes[0].hist(inventory["rms_energy"], bins=20, color="#0f766e")
        axes[1].hist(inventory["silence_ratio"], bins=20, color="#b45309")
    axes[0].set_title("RMS Energy")
    axes[1].set_title("Silence Ratio")
    for ax in axes:
        ax.set_ylabel("Files")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def _refinement_lines(refinement: pd.DataFrame) -> list[str]:
    explanation = (
        "Sub-clusters are refined groups created inside large broad clusters. "
        "A label like cluster_00_sub_01 means sub-group 01 inside the original cluster_00. "
        "A label like cluster_00_sub_uncertain means samples from cluster_00 that were not confidently assigned during refinement. "
        "It does not always mean the audio is bad."
    )
    if refinement.empty or "refined" not in refinement:
        return ["Hierarchical refinement: no refinement summary available.", explanation]
    refined = refinement[refinement["refined"].astype(str).str.lower().isin(["true", "1"])]
    if refined.empty:
        return ["Hierarchical refinement: no large clusters were split.", explanation]
    lines = ["Hierarchical refinement:", explanation]
    for _, row in refined.iterrows():
        lines.append(
            f"- {row['original_cluster']} split into {int(row['subcluster_count'])} subclusters; "
            f"largest subcluster {row['largest_subcluster']} ({int(row['largest_subcluster_size'])} segments); "
            f"sub-uncertain {int(row['sub_uncertain_count'])}"
        )
    return lines


def _write_readme(path: Path, summary: pd.DataFrame, segment_count: int, file_count: int, refinement: pd.DataFrame) -> None:
    lines = [
        "# AudioCluster Studio Dataset",
        "",
        f"Original files scanned: {file_count}",
        f"Segments exported: {segment_count}",
        f"Clusters generated: {len(summary)}",
        "",
        "Folders:",
        "- clusters/: separated audio segments",
        "- metadata/: CSV metadata and labels",
        "- visualizations/: generated plots",
        "- report/: human-readable report",
        "",
        "Labels are unsupervised Phase 1 labels. Review uncertain_noise manually.",
        "",
        *_refinement_lines(refinement),
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_html_report(path: Path, summary: pd.DataFrame, segment_count: int, file_count: int, refinement: pd.DataFrame) -> None:
    table = summary.to_html(index=False) if not summary.empty else "<p>No clusters generated.</p>"
    refinement_table = refinement.to_html(index=False) if not refinement.empty else "<p>No refinement summary available.</p>"
    refinement_explanation = (
        "Sub-clusters are refined groups created inside large broad clusters. "
        "A label like cluster_00_sub_01 means sub-group 01 inside the original cluster_00. "
        "A label like cluster_00_sub_uncertain means samples from cluster_00 that were not confidently assigned during refinement. "
        "It does not always mean the audio is bad."
    )
    html = f"""<!doctype html>
<html>
<head><meta charset="utf-8"><title>AudioCluster Studio Report</title></head>
<body>
<h1>AudioCluster Studio Separation Report</h1>
<p>Original files scanned: {file_count}</p>
<p>Segments exported: {segment_count}</p>
<h2>Cluster Summary</h2>
{table}
<h2>Hierarchical Refinement</h2>
<p>{refinement_explanation}</p>
{refinement_table}
<h2>Visualizations</h2>
<ul>
<li>umap_cluster_plot.png</li>
<li>cluster_distribution.png</li>
<li>spectrogram_grid.png</li>
<li>audio_quality_charts.png</li>
</ul>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")
