import concurrent.futures
from pathlib import Path

import pandas as pd

from app.config import SAMPLE_RATE
from app.utils.audio_utils import load_audio, write_wav


def _process_row(index, file_path, raw_dir, out_dir):
    source = raw_dir / file_path
    target = out_dir / f"{index:06d}_{source.stem}.wav"
    try:
        audio, _ = load_audio(source, sr=SAMPLE_RATE)
        write_wav(target, audio, SAMPLE_RATE)
        return {"original_file": file_path, "standardized_file": target.name, "status": "ok", "error": ""}
    except Exception as exc:
        return {"original_file": file_path, "standardized_file": "", "status": "error", "error": str(exc)}


def standardize_audio(job_dir: Path, inventory: pd.DataFrame | None = None) -> pd.DataFrame:
    raw_dir = job_dir / "raw_upload"
    out_dir = job_dir / "standardized"
    metadata_dir = job_dir / "metadata"
    out_dir.mkdir(parents=True, exist_ok=True)

    if inventory is None:
        inventory = pd.read_csv(metadata_dir / "audio_inventory.csv")

    valid_rows = inventory[inventory["status"] == "ok"] if "status" in inventory.columns else inventory

    args = [(index, row["file_path"], raw_dir, out_dir) for index, row in valid_rows.iterrows()]
    rows = []

    if args:
        with concurrent.futures.ProcessPoolExecutor() as executor:
            futures = [executor.submit(_process_row, *arg) for arg in args]
            for future in concurrent.futures.as_completed(futures):
                rows.append(future.result())

    df = pd.DataFrame(rows)
    df.to_csv(metadata_dir / "standardized_files.csv", index=False)
    return df
