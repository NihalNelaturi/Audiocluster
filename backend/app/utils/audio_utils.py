from pathlib import Path
from math import gcd
import subprocess

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from app.config import SAMPLE_RATE, SEGMENT_SECONDS


def load_audio(path: Path, sr: int | None = SAMPLE_RATE) -> tuple[np.ndarray, int]:
    try:
        audio, sample_rate = sf.read(path, dtype="float32", always_2d=True)
        mono = audio.mean(axis=1).astype(np.float32)
    except Exception:
        target_sr = sr or SAMPLE_RATE
        mono = _load_audio_with_ffmpeg(path, target_sr)
        sample_rate = target_sr
    if sr is not None and sample_rate != sr and mono.size > 0:
        divisor = gcd(sample_rate, sr)
        mono = resample_poly(mono, sr // divisor, sample_rate // divisor).astype(np.float32)
        sample_rate = sr
    return mono, sample_rate


def duration_seconds(path: Path) -> float:
    info = sf.info(path)
    return float(info.frames / info.samplerate) if info.samplerate else 0.0


def _load_audio_with_ffmpeg(path: Path, sample_rate: int) -> np.ndarray:
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-f",
        "f32le",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-",
    ]
    result = subprocess.run(command, check=True, capture_output=True, timeout=60)
    return np.frombuffer(result.stdout, dtype=np.float32).copy()


def rms_energy(audio: np.ndarray) -> float:
    if audio.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(audio))))


def silence_ratio(audio: np.ndarray, threshold: float = 0.01) -> float:
    if audio.size == 0:
        return 1.0
    return float(np.mean(np.abs(audio) < threshold))


def clipping_status(audio: np.ndarray, threshold: float = 0.99) -> str:
    if audio.size == 0:
        return "unknown"
    clipped_ratio = float(np.mean(np.abs(audio) >= threshold))
    return "clipped" if clipped_ratio > 0.001 else "ok"


def write_wav(path: Path, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(audio, -1.0, 1.0)
    sf.write(path, clipped, sample_rate, subtype="PCM_16")


def pad_or_trim_segment(audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    target_samples = int(SEGMENT_SECONDS * sample_rate)
    if audio.size >= target_samples:
        return audio[:target_samples]
    return np.pad(audio, (0, target_samples - audio.size), mode="constant")
