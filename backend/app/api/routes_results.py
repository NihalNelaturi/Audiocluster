from pathlib import Path
import json

import pandas as pd
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.jobs.job_manager import JobManager

router = APIRouter(prefix="/api/jobs", tags=["results"])
manager = JobManager()


@router.get("/{job_id}/results")
def get_results(job_id: str):
    try:
        job_dir = manager.require_job_dir(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    status = manager.status_store(job_id).read()
    metadata_dir = job_dir / "metadata"
    summary_path = metadata_dir / "cluster_summary.csv"
    labels_path = metadata_dir / "final_cluster_labels.csv"
    embedding_metadata_path = metadata_dir / "embedding_metadata.json"
    embedding_diagnostics_path = metadata_dir / "embedding_diagnostics.json"
    cluster_diagnostics_path = metadata_dir / "cluster_diagnostics.json"
    summary = pd.read_csv(summary_path) if summary_path.exists() else pd.DataFrame()
    labels = pd.read_csv(labels_path) if labels_path.exists() else pd.DataFrame()
    embedding_metadata = _embedding_metadata(embedding_metadata_path)
    embedding_diagnostics = _json_metadata(embedding_diagnostics_path, {})
    cluster_diagnostics = _json_metadata(cluster_diagnostics_path, {})
    summary_records = summary.to_dict(orient="records") if not summary.empty else []
    cluster_count = int(summary[summary["cluster_name"] != "uncertain_noise"].shape[0]) if not summary.empty else 0
    segment_count = int(len(labels))
    largest_cluster = _largest_cluster(summary)
    uncertain_noise_count = _cluster_count(summary, "uncertain_noise")

    static_base = f"/static/jobs/{job_id}"
    metadata_files = _files(metadata_dir, static_base, "metadata")
    report_files = _files(job_dir / "report", static_base, "report")
    visualization_files = _files(job_dir / "visualizations", static_base, "visualizations")

    return {
        "job_id": job_id,
        "status": status,
        "cluster_count": cluster_count,
        "segment_count": segment_count,
        "summary": {
            "total_segments": segment_count,
            "cluster_count": cluster_count,
            "largest_cluster": largest_cluster,
            "uncertain_noise_count": uncertain_noise_count,
            "many_small_clusters_warning": cluster_count > 50,
        },
        "clusters": summary_records,
        "top_clusters": _top_clusters(summary),
        "embedding_metadata": embedding_metadata,
        "embedding_diagnostics": embedding_diagnostics,
        "cluster_diagnostics": cluster_diagnostics,
        "visualizations": {
            "umap_cluster_plot": f"{static_base}/visualizations/umap_cluster_plot.png",
            "umap_cluster_plot_interactive": f"{static_base}/visualizations/umap_cluster_plot_interactive.html",
            "cluster_distribution": f"{static_base}/visualizations/cluster_distribution.png",
            "spectrogram_grid": f"{static_base}/visualizations/spectrogram_grid.png",
            "audio_quality_charts": f"{static_base}/visualizations/audio_quality_charts.png",
            "files": visualization_files,
        },
        "metadata": metadata_files,
        "reports": report_files,
        "downloads": {
            "zip": f"/api/jobs/{job_id}/download",
            "cluster_summary": f"{static_base}/metadata/cluster_summary.csv",
            "report_html": f"{static_base}/report/dataset_separation_report.html",
        },
    }


@router.get("/{job_id}/download")
def download_zip(job_id: str):
    try:
        job_dir = manager.require_job_dir(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    zip_path = job_dir / "output_zip" / "separated_audio_dataset.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Result ZIP is not available yet.")
    return FileResponse(zip_path, media_type="application/zip", filename="separated_audio_dataset.zip")


def _files(directory: Path, static_base: str, label: str) -> list[dict]:
    if not directory.exists():
        return []
    return [
        {"name": path.name, "url": f"{static_base}/{label}/{path.name}"}
        for path in sorted(directory.iterdir())
        if path.is_file()
    ]


def _top_clusters(summary: pd.DataFrame, limit: int = 20) -> list[dict]:
    if summary.empty:
        return []
    return (
        summary.sort_values(["number_of_segments", "cluster_name"], ascending=[False, True])
        .head(limit)
        .to_dict(orient="records")
    )


def _largest_cluster(summary: pd.DataFrame) -> dict | None:
    if summary.empty:
        return None
    row = summary.sort_values(["number_of_segments", "cluster_name"], ascending=[False, True]).iloc[0]
    return {"cluster_name": row["cluster_name"], "number_of_segments": int(row["number_of_segments"])}


def _cluster_count(summary: pd.DataFrame, cluster_name: str) -> int:
    if summary.empty:
        return 0
    match = summary[summary["cluster_name"] == cluster_name]
    if match.empty:
        return 0
    return int(match.iloc[0]["number_of_segments"])


def _embedding_metadata(path: Path) -> dict:
    defaults = {
        "requested_mode": "unknown",
        "embedding_source": "fallback_log_mel",
        "fallback_used": True,
        "fallback_reason": None,
        "failure_stage": None,
        "device": "unknown",
        "batch_size": None,
        "segment_count": 0,
        "embedding_dim": 0,
        "checkpoint_path": "",
        "model_source_path": "",
        "processing_time_seconds": None,
        "beats_output_type": None,
        "beats_raw_output_shape": None,
        "beats_pooling_method": None,
    }
    return {**defaults, **_json_metadata(path, {})}


def _json_metadata(path: Path, defaults: dict) -> dict:
    if not path.exists():
        return defaults
    try:
        return {**defaults, **json.loads(path.read_text(encoding="utf-8"))}
    except Exception:
        return defaults
