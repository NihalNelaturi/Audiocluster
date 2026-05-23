from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from app.config import (
    BEATS_BALANCED_MIN_CLUSTER_SIZE_FLOOR,
    BEATS_BALANCED_MIN_CLUSTER_SIZE_RATIO,
    BEATS_BALANCED_MIN_SAMPLES_FLOOR,
    BEATS_BALANCED_MIN_SAMPLES_RATIO,
    BEATS_COARSE_MIN_CLUSTER_SIZE_FLOOR,
    BEATS_COARSE_MIN_CLUSTER_SIZE_RATIO,
    BEATS_COARSE_MIN_SAMPLES_FLOOR,
    BEATS_COARSE_MIN_SAMPLES_RATIO,
    BEATS_SENSITIVE_MIN_CLUSTER_SIZE_FLOOR,
    BEATS_SENSITIVE_MIN_CLUSTER_SIZE_RATIO,
    BEATS_SENSITIVE_MIN_SAMPLES_FLOOR,
    BEATS_SENSITIVE_MIN_SAMPLES_RATIO,
    CLUSTERING_PROFILE,
    ENABLE_HIERARCHICAL_REFINEMENT,
    HDBSCAN_MIN_CLUSTER_SIZE_FLOOR,
    HDBSCAN_MIN_CLUSTER_SIZE_RATIO,
    HDBSCAN_MIN_SAMPLES_FLOOR,
    HDBSCAN_MIN_SAMPLES_RATIO,
    HYBRID_BALANCED_MIN_CLUSTER_SIZE_FLOOR,
    HYBRID_BALANCED_MIN_CLUSTER_SIZE_RATIO,
    HYBRID_BALANCED_MIN_SAMPLES_FLOOR,
    HYBRID_BALANCED_MIN_SAMPLES_RATIO,
    MIN_CLUSTER_OUTPUT_SIZE_FLOOR,
    MIN_CLUSTER_OUTPUT_SIZE_RATIO,
    REFINE_CLUSTER_MIN_SIZE,
    REFINE_CLUSTER_MIN_SIZE_RATIO,
    REFINE_MAX_SUBCLUSTERS,
    REFINE_MIN_CLUSTER_SIZE_RATIO,
    REFINE_MIN_SAMPLES_RATIO,
)


def _adaptive_hdbscan_params(n_segments: int, embedding_source: str) -> tuple[int, int]:
    floor_cluster, ratio_cluster, floor_samples, ratio_samples = _profile_params(embedding_source)
    min_cluster_size = max(floor_cluster, int(ratio_cluster * n_segments))
    min_samples = max(floor_samples, int(ratio_samples * n_segments))
    min_cluster_size = min(min_cluster_size, max(2, n_segments))
    min_samples = min(min_samples, max(1, min_cluster_size))
    return min_cluster_size, min_samples


def _profile_params(embedding_source: str) -> tuple[int, float, int, float]:
    profile = _effective_profile(embedding_source)
    if profile == "beats_sensitive":
        return (
            BEATS_SENSITIVE_MIN_CLUSTER_SIZE_FLOOR,
            BEATS_SENSITIVE_MIN_CLUSTER_SIZE_RATIO,
            BEATS_SENSITIVE_MIN_SAMPLES_FLOOR,
            BEATS_SENSITIVE_MIN_SAMPLES_RATIO,
        )
    if profile == "beats_coarse":
        return (
            BEATS_COARSE_MIN_CLUSTER_SIZE_FLOOR,
            BEATS_COARSE_MIN_CLUSTER_SIZE_RATIO,
            BEATS_COARSE_MIN_SAMPLES_FLOOR,
            BEATS_COARSE_MIN_SAMPLES_RATIO,
        )
    if profile == "beats_balanced":
        return (
            BEATS_BALANCED_MIN_CLUSTER_SIZE_FLOOR,
            BEATS_BALANCED_MIN_CLUSTER_SIZE_RATIO,
            BEATS_BALANCED_MIN_SAMPLES_FLOOR,
            BEATS_BALANCED_MIN_SAMPLES_RATIO,
        )
    if profile == "hybrid_balanced":
        return (
            HYBRID_BALANCED_MIN_CLUSTER_SIZE_FLOOR,
            HYBRID_BALANCED_MIN_CLUSTER_SIZE_RATIO,
            HYBRID_BALANCED_MIN_SAMPLES_FLOOR,
            HYBRID_BALANCED_MIN_SAMPLES_RATIO,
        )
    if profile == "fallback_balanced":
        return HDBSCAN_MIN_CLUSTER_SIZE_FLOOR, HDBSCAN_MIN_CLUSTER_SIZE_RATIO, HDBSCAN_MIN_SAMPLES_FLOOR, HDBSCAN_MIN_SAMPLES_RATIO
    return HDBSCAN_MIN_CLUSTER_SIZE_FLOOR, HDBSCAN_MIN_CLUSTER_SIZE_RATIO, HDBSCAN_MIN_SAMPLES_FLOOR, HDBSCAN_MIN_SAMPLES_RATIO


def _effective_profile(embedding_source: str) -> str:
    profile = CLUSTERING_PROFILE.lower().strip()
    allowed = {"beats_coarse", "beats_balanced", "beats_sensitive", "fallback_balanced", "hybrid_balanced"}
    if profile in allowed:
        return profile
    if profile == "sensitive":
        return "beats_sensitive" if embedding_source == "beats" else "hybrid_balanced" if embedding_source == "hybrid_beats_logmel" else "fallback_balanced"
    if profile == "coarse":
        return "beats_coarse" if embedding_source == "beats" else "fallback_balanced"
    if embedding_source == "beats":
        return "beats_balanced"
    if embedding_source == "hybrid_beats_logmel":
        return "hybrid_balanced"
    return "fallback_balanced"


def _min_cluster_output_size(n_segments: int) -> int:
    return max(MIN_CLUSTER_OUTPUT_SIZE_FLOOR, int(MIN_CLUSTER_OUTPUT_SIZE_RATIO * n_segments))


def _merge_small_clusters(labels: np.ndarray, min_output_size: int) -> np.ndarray:
    if labels.size == 0:
        return labels
    merged = labels.copy()
    positive_labels = [label for label in set(labels.tolist()) if label >= 0]
    for label in positive_labels:
        if int(np.sum(labels == label)) < min_output_size:
            merged[labels == label] = -1
    return merged


def _labels_to_names(labels: np.ndarray) -> list[str]:
    positive_labels = [label for label in set(labels.tolist()) if label >= 0]
    sorted_by_size = sorted(positive_labels, key=lambda label: (-int(np.sum(labels == label)), int(label)))
    label_map = {label: f"cluster_{idx:02d}" for idx, label in enumerate(sorted_by_size)}
    return [label_map.get(int(label), "uncertain_noise") for label in labels]


def _refine_cluster_threshold(n_segments: int) -> int:
    return max(REFINE_CLUSTER_MIN_SIZE, int(REFINE_CLUSTER_MIN_SIZE_RATIO * n_segments))


def _should_refine(labels: np.ndarray, label: int, n_segments: int) -> bool:
    if label < 0:
        return False
    size = int(np.sum(labels == label))
    if size > _refine_cluster_threshold(n_segments):
        return True
    return n_segments > 0 and (size / n_segments) > 0.45


def _subset_coordinates(embeddings: np.ndarray, indices: np.ndarray) -> np.ndarray:
    subset = embeddings[indices]
    if subset.shape[0] == 0:
        return np.empty((0, 2), dtype=np.float32)
    if subset.shape[0] < 4:
        return subset[:, : min(2, subset.shape[1])].astype(np.float32)
    try:
        pca_components = max(2, min(16, subset.shape[0], subset.shape[1]))
        values = PCA(n_components=pca_components, random_state=42).fit_transform(subset).astype(np.float32)
        return values
    except Exception:
        if subset.shape[1] >= 2:
            return subset[:, :2].astype(np.float32)
        return np.column_stack([subset[:, 0], np.zeros(subset.shape[0], dtype=np.float32)]).astype(np.float32)


def _hdbscan_subset(subset_embeddings: np.ndarray, min_cluster_size: int, min_samples: int) -> np.ndarray:
    import hdbscan

    coordinates = _subset_coordinates(subset_embeddings, np.arange(subset_embeddings.shape[0]))
    return hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, min_samples=min_samples).fit_predict(coordinates)


def _refinement_params(subset_n: int) -> tuple[int, int]:
    min_cluster_size = max(8, int(REFINE_MIN_CLUSTER_SIZE_RATIO * subset_n))
    min_samples = max(4, int(REFINE_MIN_SAMPLES_RATIO * subset_n))
    min_cluster_size = min(min_cluster_size, max(2, subset_n))
    min_samples = min(min_samples, max(1, min_cluster_size))
    return min_cluster_size, min_samples


def _refine_subset_labels(subset_embeddings: np.ndarray, indices: np.ndarray) -> np.ndarray:
    subset_n = len(indices)
    if subset_n < 20:
        return np.zeros(subset_n, dtype=int)
    try:
        min_cluster_size, min_samples = _refinement_params(subset_n)
        labels = _hdbscan_subset(subset_embeddings, min_cluster_size, min_samples)
        if np.all(labels == -1):
            return np.zeros(subset_n, dtype=int)
        labels = _merge_small_clusters(labels, max(5, int(0.002 * subset_n)))
        positive = [label for label in set(labels.tolist()) if label >= 0]
        if len(positive) > REFINE_MAX_SUBCLUSTERS:
            ranked = sorted(positive, key=lambda label: int(np.sum(labels == label)), reverse=True)
            keep = set(ranked[:REFINE_MAX_SUBCLUSTERS])
            labels = np.array([label if label in keep else -1 for label in labels], dtype=int)
            positive = [label for label in set(labels.tolist()) if label >= 0]
        if len(positive) <= 1:
            return labels

        flattened = np.full(subset_n, -1, dtype=int)
        next_label = 0
        threshold = max(REFINE_CLUSTER_MIN_SIZE, int(REFINE_CLUSTER_MIN_SIZE_RATIO * subset_n))
        ranked = sorted(positive, key=lambda label: (-int(np.sum(labels == label)), int(label)))
        for label in ranked:
            if next_label >= REFINE_MAX_SUBCLUSTERS:
                break
            local_indices = np.where(labels == label)[0]
            can_split_more = len(local_indices) > threshold and next_label < REFINE_MAX_SUBCLUSTERS - 1
            if can_split_more:
                child_min_cluster_size, child_min_samples = _refinement_params(len(local_indices))
                child_labels = _hdbscan_subset(subset_embeddings[local_indices], child_min_cluster_size, child_min_samples)
                child_labels = _merge_small_clusters(child_labels, max(5, int(0.002 * len(local_indices))))
                child_positive = [child for child in set(child_labels.tolist()) if child >= 0]
                remaining_slots = REFINE_MAX_SUBCLUSTERS - next_label
                if 1 < len(child_positive) <= remaining_slots:
                    child_ranked = sorted(child_positive, key=lambda child: (-int(np.sum(child_labels == child)), int(child)))
                    for child in child_ranked:
                        flattened[local_indices[child_labels == child]] = next_label
                        next_label += 1
                    continue
            flattened[local_indices] = next_label
            next_label += 1
        positive_flat = [label for label in set(flattened.tolist()) if label >= 0]
        if len(positive_flat) > REFINE_MAX_SUBCLUSTERS:
            ranked_flat = sorted(positive_flat, key=lambda label: int(np.sum(flattened == label)), reverse=True)
            keep = set(ranked_flat[:REFINE_MAX_SUBCLUSTERS])
            flattened = np.array([label if label in keep else -1 for label in flattened], dtype=int)
        return flattened
    except Exception:
        return np.zeros(subset_n, dtype=int)


def _apply_hierarchical_refinement(
    embeddings_dir: Path,
    metadata_dir: Path,
    labels: np.ndarray,
    base_names: list[str],
    n_samples: int,
) -> tuple[list[str], pd.DataFrame, bool]:
    rows = []
    columns = [
        "original_cluster",
        "original_size",
        "refined",
        "subcluster_count",
        "largest_subcluster",
        "largest_subcluster_size",
        "sub_uncertain_count",
    ]
    if not ENABLE_HIERARCHICAL_REFINEMENT or labels.size == 0:
        for name, size in pd.Series(base_names).value_counts().items():
            if name != "uncertain_noise":
                rows.append(
                    {
                        "original_cluster": name,
                        "original_size": int(size),
                        "refined": False,
                        "subcluster_count": 0,
                        "largest_subcluster": name,
                        "largest_subcluster_size": int(size),
                        "sub_uncertain_count": 0,
                    }
                )
        return base_names, pd.DataFrame(rows, columns=columns), False

    embeddings_path = embeddings_dir / "embeddings.npy"
    if not embeddings_path.exists():
        return base_names, pd.DataFrame(rows, columns=columns), False

    embeddings = np.load(embeddings_path)
    if embeddings.shape[0] < len(labels):
        return base_names, pd.DataFrame(rows, columns=columns), False
    refined_names = list(base_names)
    refinement_applied = False
    positive_labels = [label for label in set(labels.tolist()) if label >= 0]
    for label in positive_labels:
        indices = np.where(labels == label)[0]
        original_name = base_names[int(indices[0])] if len(indices) else f"cluster_{int(label):02d}"
        original_size = int(len(indices))
        if not _should_refine(labels, int(label), n_samples):
            rows.append(
                {
                    "original_cluster": original_name,
                    "original_size": original_size,
                    "refined": False,
                    "subcluster_count": 0,
                    "largest_subcluster": original_name,
                    "largest_subcluster_size": original_size,
                    "sub_uncertain_count": 0,
                }
            )
            continue

        subset_labels = _refine_subset_labels(embeddings[indices], indices)
        positive_sub = [sub for sub in set(subset_labels.tolist()) if sub >= 0]
        if len(positive_sub) <= 1:
            rows.append(
                {
                    "original_cluster": original_name,
                    "original_size": original_size,
                    "refined": False,
                    "subcluster_count": len(positive_sub),
                    "largest_subcluster": original_name,
                    "largest_subcluster_size": original_size,
                    "sub_uncertain_count": int(np.sum(subset_labels == -1)),
                }
            )
            continue

        refinement_applied = True
        ranked_sub = sorted(positive_sub, key=lambda sub: (-int(np.sum(subset_labels == sub)), int(sub)))
        sub_map = {sub: f"{original_name}_sub_{idx:02d}" for idx, sub in enumerate(ranked_sub)}
        for local_idx, global_idx in enumerate(indices):
            refined_names[int(global_idx)] = sub_map.get(int(subset_labels[local_idx]), f"{original_name}_sub_uncertain")
        sub_counts = pd.Series([refined_names[int(idx)] for idx in indices]).value_counts()
        rows.append(
            {
                "original_cluster": original_name,
                "original_size": original_size,
                "refined": True,
                "subcluster_count": int(len(ranked_sub)),
                "largest_subcluster": str(sub_counts.index[0]) if not sub_counts.empty else None,
                "largest_subcluster_size": int(sub_counts.iloc[0]) if not sub_counts.empty else 0,
                "sub_uncertain_count": int(sub_counts.get(f"{original_name}_sub_uncertain", 0)),
            }
        )

    return refined_names, pd.DataFrame(rows, columns=columns), refinement_applied


def cluster_embeddings(job_dir: Path, coordinates: np.ndarray | None = None) -> pd.DataFrame:
    embeddings_dir = job_dir / "embeddings"
    metadata_dir = job_dir / "metadata"
    if coordinates is None:
        coordinates = np.load(embeddings_dir / "umap_embeddings.npy")

    n_samples = coordinates.shape[0]
    embedding_source = _embedding_source(metadata_dir)
    profile = _effective_profile(embedding_source)
    if n_samples == 0:
        labels = np.array([], dtype=int)
    elif n_samples < HDBSCAN_MIN_CLUSTER_SIZE_FLOOR:
        labels = np.zeros(n_samples, dtype=int)
    else:
        try:
            import hdbscan

            min_cluster_size, min_samples = _adaptive_hdbscan_params(n_samples, embedding_source)
            model = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, min_samples=min_samples)
            labels = model.fit_predict(coordinates)
            if np.all(labels == -1):
                labels = np.zeros(n_samples, dtype=int)
        except Exception:
            labels = np.zeros(n_samples, dtype=int)
    labels = _merge_small_clusters(labels, _min_cluster_output_size(n_samples))

    embedding_index = pd.read_csv(metadata_dir / "embedding_index.csv") if (metadata_dir / "embedding_index.csv").exists() else pd.DataFrame()
    base_names = _labels_to_names(labels)
    names, refinement_summary, refinement_applied = _apply_hierarchical_refinement(embeddings_dir, metadata_dir, labels, base_names, n_samples)
    rows = []
    for idx, name in enumerate(names):
        segment_id = embedding_index.iloc[idx]["segment_id"] if idx < len(embedding_index) else f"segment_{idx:06d}"
        rows.append({"segment_id": segment_id, "cluster_label": int(labels[idx]), "cluster_name": name})
    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "final_cluster_labels.csv", index=False)
    refinement_summary.to_csv(metadata_dir / "refinement_summary.csv", index=False)
    _write_cluster_diagnostics(metadata_dir, df, n_samples, embedding_source, profile, refinement_applied)
    return df


def _embedding_source(metadata_dir: Path) -> str:
    path = metadata_dir / "embedding_metadata.json"
    if not path.exists():
        return "unknown"
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("embedding_source", "unknown")
    except Exception:
        return "unknown"


def _write_cluster_diagnostics(metadata_dir: Path, labels_df: pd.DataFrame, segment_count: int, embedding_source: str, clustering_profile: str, refinement_applied: bool) -> None:
    if labels_df.empty or segment_count == 0:
        diagnostics = {
            "embedding_source": embedding_source,
            "clustering_profile": clustering_profile,
            "total_segments": int(segment_count),
            "cluster_count": 0,
            "largest_cluster_name": None,
            "largest_cluster_size": 0,
            "largest_cluster_ratio": 0.0,
            "uncertain_noise_count": 0,
            "uncertain_noise_ratio": 0.0,
            "refined_cluster_count": 0,
            "other_small_clusters_count": 0,
            "other_small_clusters_ratio": 0.0,
            "refinement_applied": bool(refinement_applied),
            "warning_flags": [],
        }
    else:
        counts = labels_df["cluster_name"].value_counts()
        non_noise = counts[counts.index != "uncertain_noise"]
        largest_name = str(counts.index[0])
        largest_size = int(counts.iloc[0])
        uncertain_count = int(counts.get("uncertain_noise", 0))
        cluster_count = int(non_noise.shape[0])
        largest_ratio = float(largest_size / segment_count)
        uncertain_ratio = float(uncertain_count / segment_count)
        refined_cluster_count = int(non_noise.index.to_series().str.contains("_sub_").sum())
        other_small_clusters_count = int(counts.iloc[20:].sum()) if len(counts) > 20 else 0
        other_small_clusters_ratio = float(other_small_clusters_count / segment_count)
        warning_flags = []
        if cluster_count > 50:
            warning_flags.append("cluster_count_gt_50_over_fragmentation")
        if largest_ratio > 0.50:
            warning_flags.append("largest_cluster_ratio_gt_0_50")
            warning_flags.append("possible_mixed_cluster")
        if cluster_count < 5 and segment_count > 500:
            warning_flags.append("cluster_count_lt_5_large_dataset")
        if uncertain_ratio > 0.25:
            warning_flags.append("uncertain_noise_ratio_gt_0_25")
        diagnostics = {
            "embedding_source": embedding_source,
            "clustering_profile": clustering_profile,
            "total_segments": int(segment_count),
            "cluster_count": cluster_count,
            "largest_cluster_name": largest_name,
            "largest_cluster_size": largest_size,
            "largest_cluster_ratio": largest_ratio,
            "uncertain_noise_count": uncertain_count,
            "uncertain_noise_ratio": uncertain_ratio,
            "refined_cluster_count": refined_cluster_count,
            "other_small_clusters_count": other_small_clusters_count,
            "other_small_clusters_ratio": other_small_clusters_ratio,
            "refinement_applied": bool(refinement_applied),
            "warning_flags": warning_flags,
        }
    (metadata_dir / "cluster_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
