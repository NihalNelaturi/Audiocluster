from pathlib import Path

import pandas as pd
import soundfile as sf

from app.config import SUPPORTED_AUDIO_EXTENSIONS
from app.utils.audio_utils import clipping_status, load_audio, rms_energy, silence_ratio
from app.utils.file_utils import list_files


def scan_audio_inventory(job_dir: Path) -> pd.DataFrame:
    raw_dir = job_dir / "raw_upload"
    metadata_dir = job_dir / "metadata"
    metadata_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for path in list_files(raw_dir, SUPPORTED_AUDIO_EXTENSIONS):
        try:
            if path.stat().st_size < 128:
                raise ValueError("File is too small to be a valid audio file.")
            try:
                info = sf.info(path)
            except Exception:
                info = None
            audio, sample_rate = load_audio(path, sr=None)
            duration = float(info.frames / info.samplerate) if info and info.samplerate else float(audio.size / sample_rate)
            rows.append(
                {
                    "file_name": path.name,
                    "file_path": str(path.relative_to(raw_dir)),
                    "duration": duration,
                    "sample_rate": int(info.samplerate if info else sample_rate),
                    "channels": int(info.channels if info else 1),
                    "format": path.suffix.lower().lstrip("."),
                    "rms_energy": rms_energy(audio),
                    "silence_ratio": silence_ratio(audio),
                    "clipping_status": clipping_status(audio),
                    "status": "ok",
                    "error": "",
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "file_name": path.name,
                    "file_path": str(path.relative_to(raw_dir)),
                    "duration": 0.0,
                    "sample_rate": 0,
                    "channels": 0,
                    "format": path.suffix.lower().lstrip("."),
                    "rms_energy": 0.0,
                    "silence_ratio": 1.0,
                    "clipping_status": "unknown",
                    "status": "error",
                    "error": str(exc),
                }
            )

    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "audio_inventory.csv", index=False)
    return df
