import concurrent.futures
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import stft

from app.config import SAMPLE_RATE
from app.utils.audio_utils import load_audio


def log_mel_spectrogram(audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    _, _, spectrum = stft(audio, fs=sample_rate, nperseg=1024, noverlap=512, boundary=None)
    power = np.abs(spectrum) ** 2
    if power.size == 0:
        return np.zeros((64, 1), dtype=np.float32)
    mel_filter = _mel_filter_bank(sample_rate=sample_rate, n_fft=1024, n_mels=64)
    mel = mel_filter @ power
    mel = np.maximum(mel, 1e-10)
    log_mel = 10.0 * np.log10(mel)
    log_mel -= np.max(log_mel)
    return log_mel.astype(np.float32)


def _mel_filter_bank(sample_rate: int, n_fft: int, n_mels: int) -> np.ndarray:
    def hz_to_mel(hz: np.ndarray | float) -> np.ndarray | float:
        return 2595.0 * np.log10(1.0 + np.asarray(hz) / 700.0)

    def mel_to_hz(mel: np.ndarray) -> np.ndarray:
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    mel_points = np.linspace(hz_to_mel(0), hz_to_mel(sample_rate / 2), n_mels + 2)
    hz_points = mel_to_hz(mel_points)
    bins = np.floor((n_fft + 1) * hz_points / sample_rate).astype(int)
    filters = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for idx in range(1, n_mels + 1):
        left, center, right = bins[idx - 1], bins[idx], bins[idx + 1]
        if center > left:
            filters[idx - 1, left:center] = (np.arange(left, center) - left) / (center - left)
        if right > center:
            filters[idx - 1, center:right] = (right - np.arange(center, right)) / (right - center)
    return filters


def _process_segment(segment_id, segment_file, segments_dir, features_dir):
    segment_path = segments_dir / segment_file
    try:
        audio, _ = load_audio(segment_path, sr=SAMPLE_RATE)
        feature = log_mel_spectrogram(audio, SAMPLE_RATE)
        feature_file = f"{segment_id}.npy"
        np.save(features_dir / feature_file, feature)
        return {"segment_id": segment_id, "feature_file": feature_file, "status": "ok", "error": ""}
    except Exception as exc:
        return {"segment_id": segment_id, "feature_file": "", "status": "error", "error": str(exc)}


def extract_spectrogram_features(job_dir: Path, segment_mapping: pd.DataFrame | None = None) -> pd.DataFrame:
    segments_dir = job_dir / "segments"
    features_dir = job_dir / "features"
    metadata_dir = job_dir / "metadata"
    features_dir.mkdir(parents=True, exist_ok=True)

    if segment_mapping is None:
        segment_mapping = pd.read_csv(metadata_dir / "segment_mapping.csv")

    args = [(row["segment_id"], row["segment_file"], segments_dir, features_dir) for _, row in segment_mapping.iterrows()]
    rows = []
    
    if args:
        with concurrent.futures.ProcessPoolExecutor() as executor:
            futures = [executor.submit(_process_segment, *arg) for arg in args]
            for future in concurrent.futures.as_completed(futures):
                rows.append(future.result())

    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "feature_index.csv", index=False)
    return df
