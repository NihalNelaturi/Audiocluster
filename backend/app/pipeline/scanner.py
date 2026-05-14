from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

from app.utils.audio_utils import frame_rms, load_audio


def scan_audio(input_dir: Path, metadata_dir: Path, config: dict) -> pd.DataFrame:
    extensions = {ext.lower() for ext in config["audio"]["supported_extensions"]}
    files = [p for p in input_dir.rglob("*") if p.is_file() and p.suffix.lower() in extensions]
    rows = []
    for path in files:
        row = {"file_name": path.name, "file_path": str(path.resolve()), "format": path.suffix.lower().lstrip(".")}
        try:
            try:
                info = sf.info(str(path))
                sample_rate = int(info.samplerate)
                channels = int(info.channels)
                duration = float(info.duration)
            except Exception:
                sample_rate = channels = duration = None
            y, sr = load_audio(path, target_sr=None, mono=False)
            if y.size == 0:
                raise ValueError("empty audio")
            mono = y if y.ndim == 1 else np.mean(y, axis=0)
            rms = float(np.sqrt(np.mean(np.square(mono), dtype=np.float64)))
            frames = frame_rms(mono)
            threshold = max(1e-4, 0.01 * float(np.max(frames) if frames.size else 0.0))
            row.update(
                {
                    "duration": duration if duration is not None else float(mono.size / sr),
                    "sample_rate": sample_rate if sample_rate is not None else int(sr),
                    "channels": channels if channels is not None else (1 if y.ndim == 1 else int(y.shape[0])),
                    "rms_energy": rms,
                    "silence_ratio": float(np.mean(frames < threshold)) if frames.size else 1.0,
                    "clipping_status": "clipped" if np.any(np.abs(mono) >= 0.999) else "ok",
                    "status": "valid",
                    "error": "",
                }
            )
        except Exception as exc:
            row.update(
                {
                    "duration": np.nan,
                    "sample_rate": np.nan,
                    "channels": np.nan,
                    "rms_energy": np.nan,
                    "silence_ratio": np.nan,
                    "clipping_status": "unknown",
                    "status": "corrupt_or_unreadable",
                    "error": str(exc)[:300],
                }
            )
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "audio_inventory.csv", index=False)
    return df
