from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd


def export_dataset(job_dir: Path) -> Path:
    metadata_dir = job_dir / "metadata"
    staging = job_dir / "output_zip" / "separated_audio_dataset"
    if staging.exists():
        shutil.rmtree(staging)
    clusters_dir = staging / "clusters"
    metadata_out = staging / "metadata"
    viz_out = staging / "visualizations"
    report_out = staging / "report"
    for path in [clusters_dir, metadata_out, viz_out, report_out]:
        path.mkdir(parents=True, exist_ok=True)

    labels = pd.read_csv(metadata_dir / "final_cluster_labels.csv")
    for _, row in labels.iterrows():
        src = Path(row["segment_file"])
        if not src.exists():
            continue
        dst_dir = clusters_dir / row["cluster_name"]
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst_dir / f"{row['segment_id']}_{src.name}")

    for src_dir, dst_dir in [(metadata_dir, metadata_out), (job_dir / "visualizations", viz_out), (job_dir / "report", report_out)]:
        for src in src_dir.glob("*"):
            if src.is_file():
                shutil.copy2(src, dst_dir / src.name)

    zip_base = job_dir / "output_zip" / "separated_audio_dataset"
    zip_path = shutil.make_archive(str(zip_base), "zip", root_dir=job_dir / "output_zip", base_dir="separated_audio_dataset")
    return Path(zip_path)
