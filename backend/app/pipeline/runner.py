from pathlib import Path

from app.jobs.status_store import StatusStore
from app.pipeline.beats_embedder import generate_embeddings
from app.pipeline.clusterer import cluster_embeddings
from app.pipeline.exporter import export_dataset
from app.pipeline.reducer import reduce_embeddings
from app.pipeline.reporter import generate_reports
from app.pipeline.scanner import scan_audio_inventory
from app.pipeline.segmenter import segment_audio
from app.pipeline.spectrograms import extract_spectrogram_features
from app.pipeline.standardizer import standardize_audio


def run_pipeline(job_dir: Path) -> None:
    store = StatusStore(job_dir)
    try:
        store.update("scanning")
        inventory = scan_audio_inventory(job_dir)

        store.update("standardizing")
        standardize_audio(job_dir, inventory)

        store.update("segmenting")
        mapping = segment_audio(job_dir)
        if mapping.empty:
            raise RuntimeError("No usable audio segments were found after standardization.")

        store.update("extracting_spectrograms")
        feature_index = extract_spectrogram_features(job_dir, mapping)

        store.update("generating_embeddings")
        embeddings = generate_embeddings(job_dir, feature_index)
        if embeddings.shape[0] == 0:
            raise RuntimeError("No embeddings could be generated from the available segments.")

        store.update("reducing_dimensions")
        _, coordinates = reduce_embeddings(job_dir, embeddings)

        store.update("clustering")
        cluster_embeddings(job_dir, coordinates)

        store.update("exporting")
        export_dataset(job_dir)

        store.update("generating_report")
        report_details = generate_reports(job_dir)

        store.update("completed", details=report_details)
    except Exception as exc:
        store.update("failed", error=str(exc))
