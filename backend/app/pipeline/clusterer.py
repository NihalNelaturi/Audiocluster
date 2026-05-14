from __future__ import annotations

from collections import Counter
from pathlib import Path
import json

import numpy as np
import pandas as pd


def _cluster_name(label: int) -> str:
    return "uncertain_noise" if label == -1 else f"cluster_{label:02d}"


def cluster_embeddings(umap_embeddings: np.ndarray, metadata_dir: Path, config: dict) -> pd.DataFrame:
    cfg = config["clustering"]
    n = int(umap_embeddings.shape[0])
    if n < 2:
        raw_labels = np.full(n, -1, dtype=int)
        min_cluster_size = min_samples = None
    else:
        import hdbscan

        min_cluster_size = min(n, max(2, min(int(cfg["min_cluster_size_floor"]), n), int(np.ceil(float(cfg["hdbscan_min_cluster_size_ratio"]) * n))))
        min_samples = min(min_cluster_size, max(1, min(int(cfg["min_samples_floor"]), min_cluster_size), int(np.ceil(float(cfg["hdbscan_min_samples_ratio"]) * n))))
        raw_labels = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, min_samples=min_samples).fit_predict(umap_embeddings)
    before = len({int(x) for x in raw_labels if int(x) != -1})
    labels_for_remap = raw_labels.copy()
    small_threshold = None
    merged_cluster_count = 0
    merged_segment_count = 0
    if bool(cfg.get("merge_small_clusters", False)):
        counts = Counter(int(x) for x in raw_labels if int(x) != -1)
        small_threshold = max(int(cfg.get("small_cluster_min_size_floor", 0)), int(float(cfg.get("small_cluster_min_size_ratio", 0.0)) * n))
        small_labels = {label for label, size in counts.items() if size < small_threshold}
        if small_labels:
            labels_for_remap[np.isin(labels_for_remap, list(small_labels))] = -1
        merged_cluster_count = len(small_labels)
        merged_segment_count = sum(counts[label] for label in small_labels)
    counts = Counter(int(x) for x in labels_for_remap if int(x) != -1)
    ordered = [label for label, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
    label_map = {-1: -1, **{old: new for new, old in enumerate(ordered)}}
    labels = np.array([label_map[int(x)] for x in labels_for_remap], dtype=int)
    coords = pd.read_csv(metadata_dir / "umap_coordinates.csv")
    coords["raw_cluster_label"] = raw_labels
    coords["merged_cluster_label"] = labels_for_remap
    coords["cluster_label"] = labels
    coords["cluster_name"] = [_cluster_name(int(x)) for x in labels]
    coords.to_csv(metadata_dir / "final_cluster_labels.csv", index=False)
    summary = coords["cluster_name"].value_counts().rename_axis("cluster_name").reset_index(name="segment_count")
    summary.to_csv(metadata_dir / "cluster_summary.csv", index=False)
    final_counts = coords["cluster_name"].value_counts().to_dict()
    non_noise = {k: v for k, v in final_counts.items() if k != "uncertain_noise"}
    largest_name, largest_size = (None, 0) if not non_noise else max(non_noise.items(), key=lambda item: item[1])
    noise_count = int(np.sum(labels == -1))
    after = len([x for x in set(labels) if x != -1])
    diagnostics = {
        "total_segments": n,
        "cluster_count_before_merge": int(before),
        "cluster_count_after_merge": int(after),
        "num_clusters": int(after),
        "merged_small_cluster_count": int(merged_cluster_count),
        "merged_small_segment_count": int(merged_segment_count),
        "small_cluster_threshold": small_threshold,
        "uncertain_noise_count": noise_count,
        "uncertain_noise_ratio": float(noise_count / n) if n else 0.0,
        "cluster_counts": {str(k): int(v) for k, v in final_counts.items()},
        "largest_cluster_name": largest_name,
        "largest_cluster_size": int(largest_size),
        "largest_cluster_ratio": float(largest_size / n) if n else 0.0,
        "hdbscan_min_cluster_size": None if min_cluster_size is None else int(min_cluster_size),
        "hdbscan_min_samples": None if min_samples is None else int(min_samples),
        "merge_small_clusters": bool(cfg.get("merge_small_clusters", False)),
    }
    (metadata_dir / "cluster_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    return coords
