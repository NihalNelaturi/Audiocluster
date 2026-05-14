from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset

from app.config import get_checkpoint_path, resolve_device
from app.models.vae_model import ConvVAE
from app.utils.file_utils import ensure_dir


class SpectrogramDataset(Dataset):
    def __init__(self, index: pd.DataFrame):
        self.df = index[index.get("status", "") == "valid"].reset_index(drop=True) if not index.empty else index

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        spec = np.load(row["spectrogram_file"]).astype(np.float32)
        return torch.from_numpy(spec).unsqueeze(0), row["segment_id"], row["spectrogram_file"], row["segment_file"]


def get_model_info(config: dict) -> dict:
    checkpoint_path = get_checkpoint_path()
    device = resolve_device()
    return {
        "model_type": "Convolutional VAE",
        "checkpoint_path": str(checkpoint_path),
        "checkpoint_loaded": checkpoint_path.exists(),
        "latent_dim": int(config["vae"]["latent_dim"]),
        "embedding_source": "VAE encoder mu",
        "device": str(device),
        "config_name": config.get("experiment", {}).get("config_name", "unknown"),
    }


def load_vae(config: dict) -> tuple[ConvVAE, torch.device]:
    checkpoint_path = get_checkpoint_path()
    if not checkpoint_path.exists():
        raise FileNotFoundError("VAE checkpoint not found. Please place best_vae.pt in backend/models/checkpoints/")
    device = resolve_device()
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model = ConvVAE(
        latent_dim=int(checkpoint.get("latent_dim", config["vae"]["latent_dim"])),
        input_shape=tuple(checkpoint.get("input_shape", config["spectrogram"]["target_shape"])),
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    return model, device


def extract_embeddings(index: pd.DataFrame, embeddings_dir: Path, metadata_dir: Path, config: dict) -> np.ndarray:
    ensure_dir(embeddings_dir)
    dataset = SpectrogramDataset(index)
    if len(dataset) == 0:
        raise RuntimeError("No valid spectrograms available for VAE embedding extraction.")
    model, device = load_vae(config)
    batch_size = min(int(config["vae"]["batch_size"]), len(dataset))
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)
    embeddings = []
    rows = []
    offset = 0
    with torch.no_grad():
        for batch, segment_ids, spec_paths, segment_files in loader:
            batch = batch.to(device)
            mu, _ = model.encode(batch)
            emb = mu.cpu().numpy()
            embeddings.append(emb)
            for i, segment_id in enumerate(segment_ids):
                rows.append({"embedding_index": offset + i, "segment_id": segment_id, "spectrogram_file": spec_paths[i], "segment_file": segment_files[i]})
            offset += len(segment_ids)
    array = np.vstack(embeddings).astype(np.float32)
    np.save(embeddings_dir / "vae_embeddings.npy", array)
    pd.DataFrame(rows).to_csv(metadata_dir / "embedding_index.csv", index=False)
    (metadata_dir / "embedding_metadata.json").write_text(
        pd.Series({"num_embeddings": int(array.shape[0]), "embedding_dim": int(array.shape[1]), "checkpoint_path": str(get_checkpoint_path()), "device": str(device)}).to_json(indent=2),
        encoding="utf-8",
    )
    return array
