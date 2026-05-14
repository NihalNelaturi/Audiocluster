from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import soundfile as sf

from app.utils.audio_utils import load_audio
from app.utils.file_utils import ensure_dir, safe_name


def standardize_audio(inventory: pd.DataFrame, output_dir: Path, metadata_dir: Path, config: dict) -> pd.DataFrame:
    ensure_dir(output_dir)
    sr = int(config["audio"]["sample_rate"])
    rows = []
    valid = inventory[inventory.get("status", "") == "valid"].copy() if not inventory.empty else inventory
    for _, row in valid.iterrows():
        source = Path(row["file_path"])
        digest = hashlib.sha1(str(source.resolve()).encode("utf-8")).hexdigest()[:10]
        out_path = output_dir / f"{Path(safe_name(source.name)).stem}_{digest}.wav"
        try:
            y, _ = load_audio(source, target_sr=sr, mono=True)
            if y.size == 0:
                raise ValueError("empty audio after load")
            sf.write(str(out_path), y, sr, subtype="PCM_16")
            rows.append({"source_file": str(source.resolve()), "standardized_file": str(out_path.resolve()), "sample_rate": sr, "channels": 1, "status": "valid", "error": ""})
        except Exception as exc:
            rows.append({"source_file": str(source.resolve()), "standardized_file": "", "sample_rate": sr, "channels": 1, "status": "failed", "error": str(exc)[:300]})
    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "standardized_index.csv", index=False)
    return df
