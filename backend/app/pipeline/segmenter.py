from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

from app.utils.audio_utils import frame_rms, load_audio
from app.utils.file_utils import ensure_dir, safe_name


def _usable_clip(y: np.ndarray) -> tuple[bool, float, float]:
    if y.size == 0:
        return False, 0.0, 1.0
    rms = float(np.sqrt(np.mean(np.square(y), dtype=np.float64)))
    frames = frame_rms(y, frame_length=1024, hop_length=512)
    silence_ratio = float(np.mean(frames < max(1e-4, 0.01 * np.max(frames)))) if frames.size else 1.0
    return rms >= 1e-4 and silence_ratio < 0.98, rms, silence_ratio


def segment_audio(standardized: pd.DataFrame, output_dir: Path, metadata_dir: Path, config: dict) -> pd.DataFrame:
    ensure_dir(output_dir)
    sr = int(config["audio"]["sample_rate"])
    segment_samples = int(sr * float(config["audio"]["segment_seconds"]))
    rows = []
    counter = 0
    valid = standardized[standardized.get("status", "") == "valid"].copy() if not standardized.empty else standardized
    for _, row in valid.iterrows():
        source = Path(row["standardized_file"])
        try:
            y, sr = load_audio(source, target_sr=sr, mono=True)
        except Exception as exc:
            rows.append({"segment_id": "", "source_file": str(source), "segment_file": "", "status": "failed", "error": str(exc)[:300]})
            continue
        for clip_idx, start in enumerate(range(0, len(y), segment_samples)):
            clip = y[start : start + segment_samples]
            if clip.size < segment_samples:
                if start > 0 and clip.size < int(0.25 * segment_samples):
                    continue
                clip = np.pad(clip, (0, segment_samples - clip.size))
            usable, rms, silence_ratio = _usable_clip(clip)
            if not usable:
                continue
            segment_id = f"seg_{counter:08d}"
            out_path = output_dir / f"{segment_id}_{Path(safe_name(source.name)).stem}_{clip_idx:04d}.wav"
            sf.write(str(out_path), clip, sr, subtype="PCM_16")
            rows.append(
                {
                    "segment_id": segment_id,
                    "source_file": str(source.resolve()),
                    "segment_file": str(out_path.resolve()),
                    "start_seconds": round(start / sr, 4),
                    "duration_seconds": round(segment_samples / sr, 4),
                    "rms_energy": rms,
                    "silence_ratio": silence_ratio,
                    "status": "valid",
                    "error": "",
                }
            )
            counter += 1
    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "segment_mapping.csv", index=False)
    return df
