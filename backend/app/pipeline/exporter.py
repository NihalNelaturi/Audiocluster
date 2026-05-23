from pathlib import Path
import shutil
import zipfile

import pandas as pd

from app.utils.file_utils import clean_directory, copy_tree_contents, ensure_dir


def export_dataset(job_dir: Path) -> Path:
    output_dataset = job_dir / "output_dataset"
    clean_directory(output_dataset)
    clusters_root = output_dataset / "clusters"
    metadata_out = output_dataset / "metadata"
    visualizations_out = output_dataset / "visualizations"
    report_out = output_dataset / "report"
    for path in [clusters_root, metadata_out, visualizations_out, report_out]:
        ensure_dir(path)

    metadata_dir = job_dir / "metadata"
    segments_dir = job_dir / "segments"
    labels = pd.read_csv(metadata_dir / "final_cluster_labels.csv") if (metadata_dir / "final_cluster_labels.csv").exists() else pd.DataFrame()
    mapping = pd.read_csv(metadata_dir / "segment_mapping.csv") if (metadata_dir / "segment_mapping.csv").exists() else pd.DataFrame()
    merged = labels.merge(mapping, on="segment_id", how="left") if not labels.empty and not mapping.empty else pd.DataFrame()

    for _, row in merged.iterrows():
        cluster_dir = clusters_root / row["cluster_name"]
        ensure_dir(cluster_dir)
        source = segments_dir / row["segment_file"]
        if source.exists():
            shutil.copy2(source, cluster_dir / source.name)

    copy_tree_contents(metadata_dir, metadata_out)
    copy_tree_contents(job_dir / "visualizations", visualizations_out)
    copy_tree_contents(job_dir / "report", report_out)

    zip_dir = job_dir / "output_zip"
    ensure_dir(zip_dir)
    zip_path = zip_dir / "separated_audio_dataset.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file_path in output_dataset.rglob("*"):
            if file_path.is_file():
                archive.write(file_path, Path("separated_audio_dataset") / file_path.relative_to(output_dataset))
    return zip_path
