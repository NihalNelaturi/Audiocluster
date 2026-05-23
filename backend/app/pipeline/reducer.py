from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA


def _deterministic_coordinates(n_samples: int) -> np.ndarray:
    if n_samples == 0:
        return np.empty((0, 2), dtype=np.float32)
    if n_samples == 1:
        return np.array([[0.0, 0.0]], dtype=np.float32)
    x = np.linspace(-1.0, 1.0, n_samples, dtype=np.float32)
    return np.column_stack([x, np.zeros(n_samples, dtype=np.float32)])


def reduce_embeddings(job_dir: Path, embeddings: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    embeddings_dir = job_dir / "embeddings"
    metadata_dir = job_dir / "metadata"
    if embeddings is None:
        embeddings = np.load(embeddings_dir / "embeddings.npy")

    n_samples = embeddings.shape[0]
    if n_samples == 0:
        pca_embeddings = np.empty((0, 2), dtype=np.float32)
        umap_embeddings = np.empty((0, 2), dtype=np.float32)
    else:
        pca_components = max(1, min(16, n_samples, embeddings.shape[1]))
        pca = PCA(n_components=pca_components, random_state=42)
        pca_embeddings = pca.fit_transform(embeddings).astype(np.float32)

        if n_samples < 4:
            umap_embeddings = _ensure_2d(pca_embeddings, n_samples)
        else:
            try:
                import umap

                neighbors = max(2, min(15, n_samples - 1))
                reducer = umap.UMAP(n_components=2, n_neighbors=neighbors, min_dist=0.1, metric="euclidean", random_state=42)
                umap_embeddings = reducer.fit_transform(pca_embeddings).astype(np.float32)
            except Exception:
                umap_embeddings = _ensure_2d(pca_embeddings, n_samples)

    np.save(embeddings_dir / "pca_embeddings.npy", pca_embeddings)
    np.save(embeddings_dir / "umap_embeddings.npy", umap_embeddings)
    embedding_index = pd.read_csv(metadata_dir / "embedding_index.csv") if (metadata_dir / "embedding_index.csv").exists() else pd.DataFrame()
    coords = []
    for idx in range(n_samples):
        segment_id = embedding_index.iloc[idx]["segment_id"] if idx < len(embedding_index) else f"segment_{idx:06d}"
        coords.append({"segment_id": segment_id, "x": float(umap_embeddings[idx, 0]), "y": float(umap_embeddings[idx, 1])})
    pd.DataFrame(coords).to_csv(metadata_dir / "umap_coordinates.csv", index=False)
    return pca_embeddings, umap_embeddings


def _ensure_2d(values: np.ndarray, n_samples: int) -> np.ndarray:
    if values.size == 0:
        return _deterministic_coordinates(n_samples)
    if values.shape[1] >= 2:
        return values[:, :2].astype(np.float32)
    return np.column_stack([values[:, 0], np.zeros(n_samples, dtype=np.float32)]).astype(np.float32)
