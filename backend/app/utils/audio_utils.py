from __future__ import annotations

from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal


def load_audio(path: str | Path, target_sr: int | None = None, mono: bool = True) -> tuple[np.ndarray, int]:
    path = Path(path)
    try:
        y, sr = sf.read(str(path), always_2d=False, dtype="float32")
        if y.ndim == 2 and mono:
            y = np.mean(y, axis=1)
        elif y.ndim == 2:
            y = y.T
    except Exception:
        import librosa

        y, sr = librosa.load(str(path), sr=None, mono=mono)

    y = np.asarray(y, dtype=np.float32)
    if y.ndim > 1 and mono:
        y = np.mean(y, axis=0).astype(np.float32)
    if target_sr is not None and int(sr) != int(target_sr):
        y = resample_audio(y, int(sr), int(target_sr))
        sr = int(target_sr)
    return y, int(sr)


def resample_audio(y: np.ndarray, source_sr: int, target_sr: int) -> np.ndarray:
    if source_sr == target_sr:
        return y.astype(np.float32)
    divisor = gcd(source_sr, target_sr)
    up = target_sr // divisor
    down = source_sr // divisor
    return signal.resample_poly(y, up, down).astype(np.float32)


def frame_rms(y: np.ndarray, frame_length: int = 2048, hop_length: int = 512) -> np.ndarray:
    if y.size == 0:
        return np.array([], dtype=np.float32)
    if y.size < frame_length:
        y = np.pad(y, (0, frame_length - y.size))
    starts = range(0, max(1, y.size - frame_length + 1), hop_length)
    values = [np.sqrt(np.mean(np.square(y[start : start + frame_length]), dtype=np.float64)) for start in starts]
    return np.asarray(values, dtype=np.float32)


def hz_to_mel(hz: np.ndarray | float) -> np.ndarray | float:
    return 2595.0 * np.log10(1.0 + np.asarray(hz) / 700.0)


def mel_to_hz(mel: np.ndarray | float) -> np.ndarray | float:
    return 700.0 * (10.0 ** (np.asarray(mel) / 2595.0) - 1.0)


def mel_filterbank(sr: int, n_fft: int, n_mels: int, fmin: float = 0.0, fmax: float | None = None) -> np.ndarray:
    fmax = fmax or sr / 2.0
    mel_points = np.linspace(hz_to_mel(fmin), hz_to_mel(fmax), n_mels + 2)
    hz_points = mel_to_hz(mel_points)
    fft_freqs = np.linspace(0.0, sr / 2.0, n_fft // 2 + 1)

    filters = np.zeros((n_mels, len(fft_freqs)), dtype=np.float32)
    for i in range(n_mels):
        left, center, right = hz_points[i : i + 3]
        left_slope = (fft_freqs - left) / max(center - left, 1e-8)
        right_slope = (right - fft_freqs) / max(right - center, 1e-8)
        filters[i] = np.maximum(0.0, np.minimum(left_slope, right_slope))

    enorm = 2.0 / np.maximum(hz_points[2 : n_mels + 2] - hz_points[:n_mels], 1e-8)
    filters *= enorm[:, np.newaxis]
    return filters


def log_mel_spectrogram(y: np.ndarray, sr: int, n_fft: int, hop_length: int, n_mels: int) -> np.ndarray:
    _, _, zxx = signal.stft(
        y,
        fs=sr,
        window="hann",
        nperseg=n_fft,
        noverlap=n_fft - hop_length,
        nfft=n_fft,
        boundary=None,
        padded=False,
    )
    power = np.abs(zxx) ** 2
    mel = mel_filterbank(sr, n_fft, n_mels) @ power
    mel = np.maximum(mel, 1e-10)
    mel_db = 10.0 * np.log10(mel)
    mel_db -= np.max(mel_db)
    return mel_db.astype(np.float32)
