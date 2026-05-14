from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from app.utils.audio_utils import load_audio, log_mel_spectrogram
from app.utils.file_utils import ensure_dir


def fit_shape(spec: np.ndarray, target_shape: tuple[int, int]) -> np.ndarray:
    rows, cols = target_shape
    out = spec[:rows, :cols]
    if out.shape[0] < rows or out.shape[1] < cols:
        out = np.pad(out, ((0, rows - out.shape[0]), (0, cols - out.shape[1])))
    return out.astype(np.float32)


def normalize_spec(spec: np.ndarray) -> np.ndarray:
    spec = np.nan_to_num(spec, nan=0.0, posinf=0.0, neginf=0.0)
    min_v, max_v = float(np.min(spec)), float(np.max(spec))
    if max_v - min_v < 1e-8:
        return np.zeros_like(spec, dtype=np.float32)
    return ((spec - min_v) / (max_v - min_v)).astype(np.float32)


def extract_spectrograms(segments: pd.DataFrame, output_dir: Path, metadata_dir: Path, config: dict) -> pd.DataFrame:
    ensure_dir(output_dir)
    audio_cfg = config["audio"]
    spec_cfg = config["spectrogram"]
    target_shape = tuple(int(x) for x in spec_cfg["target_shape"])
    rows = []
    valid = segments[segments.get("status", "") == "valid"].copy() if not segments.empty else segments
    for _, row in valid.iterrows():
        segment_id = row["segment_id"]
        segment_file = Path(row["segment_file"])
        out_path = output_dir / f"{segment_id}.npy"
        try:
            y, sr = load_audio(segment_file, target_sr=int(audio_cfg["sample_rate"]), mono=True)
            mel = log_mel_spectrogram(y, sr, int(spec_cfg["n_fft"]), int(spec_cfg["hop_length"]), int(spec_cfg["n_mels"]))
            spec = normalize_spec(fit_shape(mel, target_shape))
            np.save(out_path, spec)
            rows.append({"segment_id": segment_id, "segment_file": str(segment_file.resolve()), "spectrogram_file": str(out_path.resolve()), "shape": f"{target_shape[0]}x{target_shape[1]}", "status": "valid", "error": ""})
        except Exception as exc:
            rows.append({"segment_id": segment_id, "segment_file": str(segment_file.resolve()), "spectrogram_file": "", "shape": "", "status": "failed", "error": str(exc)[:300]})
    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "spectrogram_index.csv", index=False)
    return df
