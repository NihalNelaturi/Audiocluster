from __future__ import annotations

from pathlib import Path

import json
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA


def reduce_embeddings(embeddings: np.ndarray, embeddings_dir: Path, metadata_dir: Path, config: dict) -> tuple[np.ndarray, np.ndarray]:
    if embeddings.ndim != 2 or embeddings.shape[0] == 0:
        raise RuntimeError("Embeddings must be a non-empty 2D array.")
    cfg = config["clustering"]
    n_samples, latent_dim = embeddings.shape
    pca_components = max(1, min(int(cfg["pca_components"]), n_samples, latent_dim))
    if n_samples >= 2:
        pca = PCA(n_components=pca_components, random_state=42)
        pca_embeddings = pca.fit_transform(embeddings).astype(np.float32)
        explained = [float(x) for x in pca.explained_variance_ratio_]
    else:
        pca_embeddings = embeddings[:, :pca_components].astype(np.float32)
        explained = []
    if n_samples > 10:
        import umap

        reducer = umap.UMAP(n_components=2, n_neighbors=max(2, min(int(cfg["umap_neighbors"]), n_samples - 1)), min_dist=float(cfg["umap_min_dist"]), metric="euclidean", random_state=42)
        umap_embeddings = reducer.fit_transform(pca_embeddings).astype(np.float32)
        method = "umap"
    else:
        umap_embeddings = np.zeros((n_samples, 2), dtype=np.float32)
        dims = min(2, pca_embeddings.shape[1])
        umap_embeddings[:, :dims] = pca_embeddings[:, :dims]
        method = "pca_fallback_for_tiny_dataset"
    np.save(embeddings_dir / "pca_embeddings.npy", pca_embeddings)
    np.save(embeddings_dir / "umap_embeddings.npy", umap_embeddings)
    index = pd.read_csv(metadata_dir / "embedding_index.csv")
    coords = index.copy()
    coords["umap_x"] = umap_embeddings[:, 0]
    coords["umap_y"] = umap_embeddings[:, 1]
    coords.to_csv(metadata_dir / "umap_coordinates.csv", index=False)
    (metadata_dir / "reduction_metadata.json").write_text(json.dumps({"num_samples": int(n_samples), "latent_dim": int(latent_dim), "pca_components": int(pca_components), "pca_explained_variance_ratio": explained, "reduction_method": method}, indent=2), encoding="utf-8")
    return pca_embeddings, umap_embeddings
