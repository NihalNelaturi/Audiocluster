from __future__ import annotations

from pathlib import Path

from app.config import get_config
from app.jobs.status_store import status_store
from app.pipeline.clusterer import cluster_embeddings
from app.pipeline.exporter import export_dataset
from app.pipeline.reducer import reduce_embeddings
from app.pipeline.reporter import generate_reports
from app.pipeline.scanner import scan_audio
from app.pipeline.segmenter import segment_audio
from app.pipeline.spectrograms import extract_spectrograms
from app.pipeline.standardizer import standardize_audio
from app.pipeline.vae_embedder import extract_embeddings


def _stage(job_id: str, stage: str, progress: int) -> None:
    status_store.set(job_id, status=stage, stage=stage, progress=progress, error=None)


def run_job(job_id: str, job_dir: Path) -> None:
    config = get_config()
    metadata_dir = job_dir / "metadata"
    try:
        _stage(job_id, "scanning", 5)
        inventory = scan_audio(job_dir / "raw_upload", metadata_dir, config)
        if inventory.empty or int((inventory["status"] == "valid").sum()) == 0:
            raise RuntimeError("Uploaded ZIP has no valid supported audio files.")

        _stage(job_id, "standardizing", 15)
        standardized = standardize_audio(inventory, job_dir / "standardized", metadata_dir, config)
        _stage(job_id, "segmenting", 28)
        segments = segment_audio(standardized, job_dir / "segments", metadata_dir, config)
        if segments.empty:
            raise RuntimeError("No usable audio segments were produced from the upload.")

        _stage(job_id, "extracting_spectrograms", 42)
        spectrogram_index = extract_spectrograms(segments, job_dir / "spectrograms", metadata_dir, config)
        _stage(job_id, "generating_vae_embeddings", 56)
        embeddings = extract_embeddings(spectrogram_index, job_dir / "embeddings", metadata_dir, config)
        _stage(job_id, "reducing_dimensions", 68)
        _, umap_embeddings = reduce_embeddings(embeddings, job_dir / "embeddings", metadata_dir, config)
        _stage(job_id, "clustering", 78)
        cluster_embeddings(umap_embeddings, metadata_dir, config)
        _stage(job_id, "generating_report", 88)
        generate_reports(job_dir, config)
        _stage(job_id, "exporting", 94)
        zip_path = export_dataset(job_dir)
        status_store.set(job_id, status="completed", stage="completed", progress=100, error=None, zip_path=str(zip_path))
    except Exception as exc:
        status_store.set(job_id, status="failed", stage="failed", error=str(exc), progress=100)
