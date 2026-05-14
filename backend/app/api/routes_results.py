from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.jobs.job_manager import get_job_dir
from app.jobs.status_store import status_store
from app.pipeline.vae_embedder import get_model_info
from app.config import get_config


router = APIRouter(prefix="/api/jobs", tags=["results"])


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/{job_id}/results")
def get_results(job_id: str):
    status = status_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found.")
    job_dir = get_job_dir(job_id)
    metadata_dir = job_dir / "metadata"
    if not (metadata_dir / "final_cluster_labels.csv").exists():
        raise HTTPException(status_code=404, detail="Results are not available yet.")
    cluster_summary = []
    summary_path = metadata_dir / "cluster_summary.csv"
    if summary_path.exists():
        cluster_summary = pd.read_csv(summary_path).to_dict(orient="records")
    base = f"/static/jobs/{job_id}"
    return {
        "job_id": job_id,
        "status": status,
        "model": get_model_info(get_config()),
        "quality": _read_json(metadata_dir / "experiment_quality_summary.json"),
        "diagnostics": _read_json(metadata_dir / "cluster_diagnostics.json"),
        "cluster_summary": cluster_summary,
        "plot_urls": {
            "umap": f"{base}/visualizations/umap_cluster_plot.png",
            "cluster_distribution": f"{base}/visualizations/cluster_distribution.png",
            "spectrogram_grid": f"{base}/visualizations/spectrogram_grid.png",
        },
        "report_urls": {
            "html": f"{base}/report/dataset_separation_report.html",
            "readme": f"{base}/report/dataset_readme.md",
        },
        "download_urls": {
            "zip": f"/api/jobs/{job_id}/download",
            "cluster_summary": f"{base}/metadata/cluster_summary.csv",
            "final_labels": f"{base}/metadata/final_cluster_labels.csv",
        },
    }


@router.get("/{job_id}/download")
def download_zip(job_id: str):
    status = status_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found.")
    job_dir = get_job_dir(job_id)
    zip_path = job_dir / "output_zip" / "separated_audio_dataset.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="ZIP output is not available yet.")
    return FileResponse(zip_path, filename="separated_audio_dataset.zip", media_type="application/zip")
