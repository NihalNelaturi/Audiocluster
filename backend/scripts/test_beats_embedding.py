from __future__ import annotations

import json
import tempfile
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    backend_dir = script_dir.parent
    app_dir = backend_dir / "app"

    import sys

    sys.path.insert(0, str(backend_dir))
    sys.path.insert(0, str(app_dir.parent))

    from app.config import BEATS_TARGET_SAMPLE_RATE
    from app.pipeline.beats_embedder import generate_embeddings

    try:
        with tempfile.TemporaryDirectory(prefix="audiocluster_beats_smoke_") as temp_dir:
            job_dir = Path(temp_dir) / "job"
            segments_dir = job_dir / "segments"
            features_dir = job_dir / "features"
            metadata_dir = job_dir / "metadata"
            embeddings_dir = job_dir / "embeddings"
            for path in [segments_dir, features_dir, metadata_dir, embeddings_dir]:
                path.mkdir(parents=True, exist_ok=True)

            segment_id = "segment_000000"
            segment_file = f"{segment_id}.wav"
            feature_file = f"{segment_id}.npy"

            sample_rate = BEATS_TARGET_SAMPLE_RATE
            duration_seconds = 3
            t = np.linspace(0, duration_seconds, sample_rate * duration_seconds, endpoint=False)
            audio = (0.2 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
            sf.write(segments_dir / segment_file, audio, sample_rate, subtype="PCM_16")

            feature = np.tile(np.linspace(-20.0, 0.0, 96, dtype=np.float32), (64, 1))
            np.save(features_dir / feature_file, feature)

            pd.DataFrame(
                [
                    {
                        "segment_id": segment_id,
                        "segment_file": segment_file,
                        "original_file": "beats_smoke.wav",
                        "start_time": 0.0,
                        "end_time": 3.0,
                        "duration": 3.0,
                        "rms_energy": float(np.sqrt(np.mean(audio**2))),
                        "silence_ratio": 0.0,
                    }
                ]
            ).to_csv(metadata_dir / "segment_mapping.csv", index=False)

            feature_index = pd.DataFrame([{"segment_id": segment_id, "feature_file": feature_file, "status": "ok", "error": ""}])
            feature_index.to_csv(metadata_dir / "feature_index.csv", index=False)

            generate_embeddings(job_dir, feature_index)
            metadata_path = metadata_dir / "embedding_metadata.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

            print(f"embedding_source: {metadata.get('embedding_source')}")
            print(f"fallback_used: {metadata.get('fallback_used')}")
            print(f"fallback_reason: {metadata.get('fallback_reason')}")
            print(f"device: {metadata.get('device')}")
            print(f"embedding_dim: {metadata.get('embedding_dim')}")
            print(f"segment_count: {metadata.get('segment_count')}")

            if metadata.get("embedding_source") == "beats" and metadata.get("fallback_used") is False:
                print("REAL BEATS TEST PASSED")
                return 0

            print("REAL BEATS TEST NOT ACTIVE — fallback used")
            return 2
    except Exception as exc:
        print(f"REAL BEATS TEST ERROR: {exc}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
