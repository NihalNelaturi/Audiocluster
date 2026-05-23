import concurrent.futures
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import SAMPLE_RATE, SEGMENT_SECONDS
from app.utils.audio_utils import load_audio, pad_or_trim_segment, rms_energy, silence_ratio, write_wav


MIN_RMS = 0.002
MAX_SILENCE_RATIO = 0.995


def _process_segment_file(path, segments_dir, segment_samples):
    file_rows = []
    try:
        audio, _ = load_audio(path, sr=SAMPLE_RATE)
        true_duration = float(audio.size / SAMPLE_RATE)
        if audio.size == 0 or rms_energy(audio) < MIN_RMS or silence_ratio(audio) >= MAX_SILENCE_RATIO:
            return []

        starts = [0] if audio.size < segment_samples else range(0, audio.size - segment_samples + 1, segment_samples)
        local_index = 0
        for start_sample in starts:
            raw_clip = audio[start_sample : start_sample + segment_samples]
            clip_duration = min(float(raw_clip.size / SAMPLE_RATE), SEGMENT_SECONDS)
            if raw_clip.size == 0 or rms_energy(raw_clip) < MIN_RMS:
                continue
            
            segment = pad_or_trim_segment(raw_clip, SAMPLE_RATE)
            segment_id = f"{path.stem}_seg_{local_index:04d}"
            segment_file = f"{segment_id}.wav"
            write_wav(segments_dir / segment_file, segment, SAMPLE_RATE)
            
            start_time = float(start_sample / SAMPLE_RATE)
            file_rows.append(
                {
                    "segment_id": segment_id,
                    "segment_file": segment_file,
                    "original_file": path.name,
                    "start_time": start_time,
                    "end_time": min(start_time + clip_duration, true_duration),
                    "duration": clip_duration,
                    "rms_energy": rms_energy(raw_clip),
                    "silence_ratio": silence_ratio(raw_clip),
                }
            )
            local_index += 1
    except Exception:
        pass
    return file_rows

def segment_audio(job_dir: Path) -> pd.DataFrame:
    standardized_dir = job_dir / "standardized"
    segments_dir = job_dir / "segments"
    metadata_dir = job_dir / "metadata"
    segments_dir.mkdir(parents=True, exist_ok=True)

    segment_samples = int(SEGMENT_SECONDS * SAMPLE_RATE)
    paths = list(sorted(standardized_dir.glob("*.wav")))
    
    rows = []
    if paths:
        with concurrent.futures.ProcessPoolExecutor() as executor:
            futures = [executor.submit(_process_segment_file, p, segments_dir, segment_samples) for p in paths]
            for future in concurrent.futures.as_completed(futures):
                rows.extend(future.result())

    # Sort rows by original file and start time for determinism
    rows.sort(key=lambda x: (x["original_file"], x["start_time"]))

    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "segment_mapping.csv", index=False)
    return df
