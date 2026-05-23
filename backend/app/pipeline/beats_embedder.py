import importlib.util
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.config import (
    BEATS_BATCH_SIZE,
    BEATS_CHECKPOINT_PATH,
    BEATS_DEVICE,
    BEATS_MODEL_SOURCE_PATH,
    BEATS_TARGET_SAMPLE_RATE,
    EMBEDDING_MODE,
    EMBEDDING_VARIANT,
    SEGMENT_SECONDS,
)
from app.utils.audio_utils import load_audio

logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


FALLBACK_REASONS = {
    "manual_fallback_mode",
    "torch_not_installed",
    "torchaudio_not_available",
    "beats_source_missing",
    "checkpoint_missing",
    "checkpoint_load_failed",
    "model_init_failed",
    "inference_failed",
    "invalid_embedding_output",
}


class BeatsEmbedder:
    def __init__(
        self,
        model_source_path: Path = BEATS_MODEL_SOURCE_PATH,
        checkpoint_path: Path = BEATS_CHECKPOINT_PATH,
        requested_mode: str = EMBEDDING_MODE,
        embedding_variant: str = EMBEDDING_VARIANT,
        device: str = BEATS_DEVICE,
        batch_size: int = BEATS_BATCH_SIZE,
    ):
        self.model_source_path = model_source_path
        self.checkpoint_path = checkpoint_path
        self.requested_mode = requested_mode.lower().strip()
        self.embedding_variant = embedding_variant.lower().strip()
        self.configured_device = device
        self.batch_size = max(1, int(batch_size))
        self.target_sample_rate = BEATS_TARGET_SAMPLE_RATE
        self.target_samples = int(SEGMENT_SECONDS * self.target_sample_rate)
        self.using_fallback = True
        self.embedding_source = "fallback_log_mel"
        self.fallback_reason: str | None = None
        self.failure_stage: str | None = None
        self.device = "unknown"
        self.warnings: list[str] = []
        self.model = None
        self.torch = None
        self.torchaudio = None
        self.beats_output_type: str | None = None
        self.beats_raw_output_shape: list[int] | None = None
        self.beats_pooling_method: str | None = None

    def should_try_beats(self) -> bool:
        if self.requested_mode == "fallback":
            self._set_fallback("manual_fallback_mode", "mode_selection")
            return False
        if self.requested_mode not in {"auto", "beats"}:
            self._set_fallback("manual_fallback_mode", "mode_selection")
            return False
        if self.requested_mode == "auto":
            if not self.model_source_path.exists():
                self._set_fallback("beats_source_missing", "model_discovery")
                return False
            if not self.checkpoint_path.exists():
                self._set_fallback("checkpoint_missing", "model_discovery")
                return False
        return True

    def load_model(self) -> bool:
        if not self.should_try_beats():
            logger.info("Using fallback embeddings: %s", self.fallback_reason)
            return False
        try:
            import torch
        except Exception:
            self._set_fallback("torch_not_installed", "dependency_import")
            logger.warning("Torch is unavailable; using fallback log-mel embeddings.")
            return False

        try:
            import torchaudio

            self.torchaudio = torchaudio
        except Exception:
            self.warnings.append("torchaudio_not_available")
            logger.warning("torchaudio is unavailable; BEATs preprocessing will use librosa.resample.")

        if not self.model_source_path.exists():
            self._set_fallback("beats_source_missing", "model_discovery")
            logger.warning("BEATs source file missing: %s", self.model_source_path)
            return False
        if not self.checkpoint_path.exists():
            self._set_fallback("checkpoint_missing", "model_discovery")
            logger.warning("BEATs checkpoint missing: %s", self.checkpoint_path)
            return False

        self.torch = torch
        self.device = self._select_device(torch)
        logger.info("Loading BEATs checkpoint on device=%s from %s", self.device, self.checkpoint_path)

        try:
            checkpoint = torch.load(self.checkpoint_path, map_location=self.device)
        except Exception as exc:
            self._set_fallback("checkpoint_load_failed", "checkpoint_load")
            logger.exception("BEATs checkpoint load failed: %s", exc)
            return False

        try:
            module = self._load_beats_module()
            config_payload = checkpoint.get("cfg", {}) if isinstance(checkpoint, dict) else {}
            config = module.BEATsConfig(config_payload)
            model = module.BEATs(config)
            state_dict = checkpoint.get("model", checkpoint) if isinstance(checkpoint, dict) else checkpoint
            model.load_state_dict(state_dict, strict=False)
            model.to(self.device)
            model.eval()
            self.model = model
        except Exception as exc:
            self._set_fallback("model_init_failed", "model_init")
            logger.exception("BEATs model initialization failed: %s", exc)
            return False

        self.using_fallback = False
        self.embedding_source = "beats"
        self.fallback_reason = None
        self.failure_stage = None
        logger.info("BEATs model loaded successfully.")
        return True

    def embed_segments(self, segment_paths: list[Path]) -> np.ndarray:
        if self.model is None or self.torch is None:
            raise RuntimeError("BEATs model is not loaded.")
        if not segment_paths:
            return np.empty((0, 0), dtype=np.float32)

        embeddings = []
        total_batches = (len(segment_paths) + self.batch_size - 1) // self.batch_size
        start = time.perf_counter()
        for batch_index, offset in enumerate(range(0, len(segment_paths), self.batch_size), start=1):
            batch_paths = segment_paths[offset : offset + self.batch_size]
            logger.info("BEATs embedding batch %s/%s (%s segments)", batch_index, total_batches, len(batch_paths))
            try:
                waveforms = [self._preprocess_waveform(path) for path in batch_paths]
                batch = self.torch.tensor(np.stack(waveforms), dtype=self.torch.float32, device=self.device)
                with self.torch.no_grad():
                    output = self._run_model(batch)
                batch_embeddings = self._to_embedding_matrix(output, len(batch_paths))
                embeddings.append(batch_embeddings)
            except Exception as exc:
                self._set_fallback("inference_failed", "inference")
                logger.exception("BEATs inference failed: %s", exc)
                raise

        embedding_array = np.vstack(embeddings).astype(np.float32)
        if not self._valid_embedding_array(embedding_array, len(segment_paths)):
            self._set_fallback("invalid_embedding_output", "output_validation")
            raise RuntimeError("BEATs output was invalid.")
        logger.info("BEATs embeddings complete in %.2fs", time.perf_counter() - start)
        return _normalize_embeddings(embedding_array)

    def embed_feature(self, feature: np.ndarray) -> np.ndarray:
        return self._fallback_embedding(feature)

    def fallback_embeddings(self, features_dir: Path, feature_index: pd.DataFrame) -> tuple[np.ndarray, list[dict[str, Any]]]:
        rows = []
        embeddings = []
        for _, row in feature_index.iterrows():
            if row.get("status", "ok") != "ok":
                continue
            feature_path = features_dir / row["feature_file"]
            try:
                feature = np.load(feature_path)
                embedding = self.embed_feature(feature)
                embeddings.append(embedding)
                rows.append(
                    {
                        "segment_id": row["segment_id"],
                        "embedding_index": len(embeddings) - 1,
                        "embedding_source": "fallback_log_mel",
                    }
                )
            except Exception as exc:
                logger.warning("Fallback embedding failed for %s: %s", row.get("segment_id", "unknown"), exc)
                continue
        embedding_array = np.vstack(embeddings).astype(np.float32) if embeddings else np.empty((0, 256), dtype=np.float32)
        return embedding_array, rows

    def fallback_embeddings_for_feature_rows(self, features_dir: Path, feature_rows: pd.DataFrame) -> np.ndarray:
        embeddings = []
        for _, row in feature_rows.iterrows():
            feature = np.load(features_dir / row["feature_file"])
            embeddings.append(self.embed_feature(feature))
        return np.vstack(embeddings).astype(np.float32) if embeddings else np.empty((0, 256), dtype=np.float32)

    def metadata(self, segment_count: int, embedding_dim: int, processing_time_seconds: float) -> dict[str, Any]:
        return {
            "requested_mode": self.requested_mode,
            "embedding_source": self.embedding_source,
            "embedding_variant": self.embedding_variant,
            "fallback_used": self.embedding_source == "fallback_log_mel",
            "fallback_reason": self.fallback_reason,
            "failure_stage": self.failure_stage,
            "device": self.device,
            "batch_size": self.batch_size,
            "segment_count": int(segment_count),
            "embedding_dim": int(embedding_dim),
            "checkpoint_path": str(self.checkpoint_path),
            "model_source_path": str(self.model_source_path),
            "processing_time_seconds": round(float(processing_time_seconds), 3),
            "beats_output_type": self.beats_output_type,
            "beats_raw_output_shape": self.beats_raw_output_shape,
            "beats_pooling_method": self.beats_pooling_method,
            "warnings": self.warnings,
        }

    def _fallback_embedding(self, feature: np.ndarray) -> np.ndarray:
        mean = feature.mean(axis=1)
        std = feature.std(axis=1)
        p10 = np.percentile(feature, 10, axis=1)
        p90 = np.percentile(feature, 90, axis=1)
        embedding = np.concatenate([mean, std, p10, p90]).astype(np.float32)
        norm = np.linalg.norm(embedding)
        return embedding / norm if norm > 0 else embedding

    def _select_device(self, torch_module: Any) -> str:
        if self.configured_device == "auto":
            return "cuda" if torch_module.cuda.is_available() else "cpu"
        return self.configured_device

    def _load_beats_module(self) -> Any:
        spec = importlib.util.spec_from_file_location("audiocluster_beats_model", self.model_source_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not import BEATs source from {self.model_source_path}")
        module = importlib.util.module_from_spec(spec)
        beats_dir = str(self.model_source_path.parent)
        sys.path.insert(0, beats_dir)
        try:
            spec.loader.exec_module(module)
        finally:
            try:
                sys.path.remove(beats_dir)
            except ValueError:
                pass
        if not hasattr(module, "BEATs") or not hasattr(module, "BEATsConfig"):
            raise RuntimeError("BEATs.py must expose BEATs and BEATsConfig.")
        return module

    def _preprocess_waveform(self, path: Path) -> np.ndarray:
        audio, sample_rate = load_audio(path, sr=None)
        audio = np.asarray(audio, dtype=np.float32)
        audio = self._resample(audio, sample_rate)
        audio = _safe_normalize(audio)
        if audio.size >= self.target_samples:
            audio = audio[: self.target_samples]
        else:
            audio = np.pad(audio, (0, self.target_samples - audio.size), mode="constant")
        return audio.astype(np.float32)

    def _resample(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        if sample_rate == self.target_sample_rate:
            return audio
        if self.torchaudio is not None and self.torch is not None:
            tensor = self.torch.tensor(audio, dtype=self.torch.float32).unsqueeze(0)
            resampled = self.torchaudio.functional.resample(tensor, sample_rate, self.target_sample_rate)
            return resampled.squeeze(0).cpu().numpy().astype(np.float32)
        try:
            import librosa

            return librosa.resample(audio, orig_sr=sample_rate, target_sr=self.target_sample_rate).astype(np.float32)
        except Exception as exc:
            raise RuntimeError(f"Resampling failed without torchaudio: {exc}") from exc

    def _run_model(self, batch: Any) -> Any:
        padding_mask = self.torch.zeros(batch.shape, dtype=self.torch.bool, device=self.device)
        if self.embedding_variant in {"features", "hybrid"} and hasattr(self.model, "preprocess"):
            return self._extract_hidden_features(batch, padding_mask)
        if hasattr(self.model, "extract_features"):
            try:
                return self.model.extract_features(batch, padding_mask=padding_mask)
            except TypeError:
                return self.model.extract_features(batch)
        return self.model(batch)

    def _extract_hidden_features(self, batch: Any, padding_mask: Any) -> Any:
        fbank = self.model.preprocess(batch)
        if padding_mask is not None:
            padding_mask = self.model.forward_padding_mask(fbank, padding_mask)
        fbank = fbank.unsqueeze(1)
        features = self.model.patch_embedding(fbank)
        features = features.reshape(features.shape[0], features.shape[1], -1)
        features = features.transpose(1, 2)
        features = self.model.layer_norm(features)
        if padding_mask is not None:
            padding_mask = self.model.forward_padding_mask(features, padding_mask)
        if self.model.post_extract_proj is not None:
            features = self.model.post_extract_proj(features)
        x = self.model.dropout_input(features)
        x, _ = self.model.encoder(x, padding_mask=padding_mask)
        return {"hidden_features": x, "padding_mask": padding_mask}

    def _to_embedding_matrix(self, output: Any, expected_batch_size: int) -> np.ndarray:
        if isinstance(output, dict):
            self.beats_output_type = "dict"
            for key in ["hidden_features", "x", "features", "embedding", "embeddings", "logits"]:
                if key in output:
                    output = output[key]
                    break
        elif isinstance(output, (tuple, list)):
            self.beats_output_type = "tuple"
            output = output[0]
        else:
            self.beats_output_type = type(output).__name__

        if not hasattr(output, "detach"):
            raise RuntimeError("BEATs output is not a torch tensor.")
        tensor = output.detach()
        self.beats_raw_output_shape = [int(dim) for dim in tensor.shape]
        if tensor.ndim == 3:
            tensor = tensor.mean(dim=1)
            self.beats_pooling_method = "mean_pool_time"
        elif tensor.ndim == 1:
            tensor = tensor.unsqueeze(0)
            self.beats_pooling_method = "unsqueeze_single_vector"
        else:
            self.beats_pooling_method = "none"
        if tensor.ndim != 2 or tensor.shape[0] != expected_batch_size:
            raise RuntimeError(f"Unexpected BEATs output shape: {tuple(tensor.shape)}")
        return tensor.cpu().numpy().astype(np.float32)

    def _valid_embedding_array(self, embeddings: np.ndarray, expected_rows: int) -> bool:
        return embeddings.ndim == 2 and embeddings.shape[0] == expected_rows and embeddings.shape[1] > 0 and np.isfinite(embeddings).all()

    def _set_fallback(self, reason: str, stage: str) -> None:
        self.using_fallback = True
        self.embedding_source = "fallback_log_mel"
        self.fallback_reason = reason if reason in FALLBACK_REASONS else "inference_failed"
        self.failure_stage = stage


def generate_embeddings(job_dir: Path, feature_index: pd.DataFrame | None = None) -> np.ndarray:
    start = time.perf_counter()
    features_dir = job_dir / "features"
    segments_dir = job_dir / "segments"
    embeddings_dir = job_dir / "embeddings"
    metadata_dir = job_dir / "metadata"
    embeddings_dir.mkdir(parents=True, exist_ok=True)

    if feature_index is None:
        feature_index = pd.read_csv(metadata_dir / "feature_index.csv")

    embedder = BeatsEmbedder()
    logger.info("Generating embeddings with requested_mode=%s variant=%s", embedder.requested_mode, embedder.embedding_variant)

    try:
        if embedder.load_model():
            segment_paths, segment_ids, feature_rows = _segment_paths_for_feature_index(metadata_dir, segments_dir, feature_index)
            beats_embeddings = embedder.embed_segments(segment_paths)
            if embedder.embedding_variant == "hybrid":
                fallback_embeddings = embedder.fallback_embeddings_for_feature_rows(features_dir, feature_rows)
                if fallback_embeddings.shape[0] != beats_embeddings.shape[0]:
                    raise RuntimeError("Hybrid embedding alignment failed.")
                embedding_array = np.concatenate(
                    [_normalize_embeddings(beats_embeddings), _normalize_embeddings(fallback_embeddings)],
                    axis=1,
                ).astype(np.float32)
                embedder.embedding_source = "hybrid_beats_logmel"
            else:
                embedding_array = beats_embeddings
            rows = [
                {"segment_id": segment_id, "embedding_index": idx, "embedding_source": embedder.embedding_source}
                for idx, segment_id in enumerate(segment_ids)
            ]
        else:
            embedding_array, rows = embedder.fallback_embeddings(features_dir, feature_index)
    except Exception:
        logger.warning("Falling back to log-mel embeddings after BEATs failure: %s", embedder.fallback_reason)
        embedding_array, rows = embedder.fallback_embeddings(features_dir, feature_index)

    if embedding_array.shape[0] == 0:
        _write_embedding_outputs(embeddings_dir, metadata_dir, embedding_array, rows, embedder, start)
        raise RuntimeError("No embeddings could be generated by BEATs or fallback log-mel embedding.")

    _write_embedding_outputs(embeddings_dir, metadata_dir, embedding_array, rows, embedder, start)
    return embedding_array


def _segment_paths_for_feature_index(metadata_dir: Path, segments_dir: Path, feature_index: pd.DataFrame) -> tuple[list[Path], list[str], pd.DataFrame]:
    mapping = pd.read_csv(metadata_dir / "segment_mapping.csv")
    valid_features = feature_index[feature_index["status"] == "ok"] if "status" in feature_index.columns else feature_index
    merged = valid_features.merge(mapping, on="segment_id", how="inner")
    segment_paths = [segments_dir / row["segment_file"] for _, row in merged.iterrows()]
    segment_ids = [row["segment_id"] for _, row in merged.iterrows()]
    return segment_paths, segment_ids, merged


def _write_embedding_outputs(
    embeddings_dir: Path,
    metadata_dir: Path,
    embedding_array: np.ndarray,
    rows: list[dict[str, Any]],
    embedder: BeatsEmbedder,
    start_time: float,
) -> None:
    np.save(embeddings_dir / "embeddings.npy", embedding_array.astype(np.float32))
    pd.DataFrame(rows).to_csv(metadata_dir / "embedding_index.csv", index=False)
    embedding_dim = int(embedding_array.shape[1]) if embedding_array.ndim == 2 and embedding_array.shape[0] else 0
    metadata = embedder.metadata(
        segment_count=int(embedding_array.shape[0]) if embedding_array.ndim == 2 else 0,
        embedding_dim=embedding_dim,
        processing_time_seconds=time.perf_counter() - start_time,
    )
    (metadata_dir / "embedding_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    diagnostics = _embedding_diagnostics(embedding_array, metadata["embedding_source"])
    (metadata_dir / "embedding_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    logger.info(
        "Embedding generation complete: source=%s segments=%s dim=%s fallback_reason=%s",
        metadata["embedding_source"],
        metadata["segment_count"],
        metadata["embedding_dim"],
        metadata["fallback_reason"],
    )


def _safe_normalize(audio: np.ndarray) -> np.ndarray:
    if audio.size == 0:
        return audio.astype(np.float32)
    audio = audio - float(np.mean(audio))
    peak = float(np.max(np.abs(audio)))
    if peak > 1e-6:
        audio = audio / peak
    return np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)


def _normalize_embeddings(embeddings: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norms[norms <= 1e-12] = 1.0
    return (embeddings / norms).astype(np.float32)


def _embedding_diagnostics(embeddings: np.ndarray, embedding_source: str) -> dict[str, Any]:
    finite = embeddings[np.isfinite(embeddings)]
    diagnostics = {
        "embedding_source": embedding_source,
        "embedding_shape": [int(dim) for dim in embeddings.shape],
        "embedding_dim": int(embeddings.shape[1]) if embeddings.ndim == 2 and embeddings.shape[0] else 0,
        "mean": float(np.mean(finite)) if finite.size else 0.0,
        "std": float(np.std(finite)) if finite.size else 0.0,
        "min": float(np.min(finite)) if finite.size else 0.0,
        "max": float(np.max(finite)) if finite.size else 0.0,
        "average_l2_norm": 0.0,
        "pairwise_distance_mean": 0.0,
        "pairwise_distance_std": 0.0,
        "zero_variance_dimension_count": 0,
        "duplicate_embedding_count": 0,
        "nan_count": int(np.isnan(embeddings).sum()),
        "inf_count": int(np.isinf(embeddings).sum()),
    }
    if embeddings.ndim != 2 or embeddings.shape[0] == 0:
        return diagnostics

    diagnostics["average_l2_norm"] = float(np.linalg.norm(embeddings, axis=1).mean())
    diagnostics["zero_variance_dimension_count"] = int(np.sum(np.nan_to_num(np.var(embeddings, axis=0)) <= 1e-12))
    diagnostics["duplicate_embedding_count"] = int(embeddings.shape[0] - np.unique(embeddings, axis=0).shape[0])

    sample = embeddings
    if embeddings.shape[0] > 1000:
        rng = np.random.default_rng(42)
        sample = embeddings[rng.choice(embeddings.shape[0], size=1000, replace=False)]
    if sample.shape[0] > 1:
        from sklearn.metrics import pairwise_distances

        distances = pairwise_distances(sample, metric="euclidean")
        upper = distances[np.triu_indices(sample.shape[0], k=1)]
        diagnostics["pairwise_distance_mean"] = float(np.mean(upper)) if upper.size else 0.0
        diagnostics["pairwise_distance_std"] = float(np.std(upper)) if upper.size else 0.0
    return diagnostics
