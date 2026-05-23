# AudioCluster Studio

Phase 1 local web app for unsupervised raw audio dataset separation.

## What It Does

- Upload a ZIP containing `.wav`, `.mp3`, `.flac`, `.ogg`, or `.m4a` files.
- Stream the ZIP to disk in chunks with a `2048 MB` limit.
- Safely extract audio files with path traversal protection.
- Convert audio to 22.05 kHz mono WAV.
- Split audio into 3-second segments, with safe handling for short files.
- Generate log-mel spectrogram features and fallback embeddings.
- Run PCA, UMAP, and HDBSCAN with small-dataset fallbacks.
- Export cluster folders, metadata CSVs, visualizations, reports, and a ZIP.

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run_backend.py
```

Backend URL:

```text
http://localhost:8000
```

Health check:

```text
http://localhost:8000/health
```

FFmpeg is recommended for reliable `.mp3` and `.m4a` decoding through librosa/audioread.

## Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Frontend URL:

```text
http://localhost:3000
```

If your shell allows the npm shim, `npm install` and `npm run dev` are equivalent.

## Output ZIP

The final download contains:

```text
separated_audio_dataset/
├── clusters/
├── metadata/
│   ├── audio_inventory.csv
│   ├── segment_mapping.csv
│   ├── final_cluster_labels.csv
│   └── cluster_summary.csv
├── visualizations/
│   ├── umap_cluster_plot.png
│   ├── cluster_distribution.png
│   ├── spectrogram_grid.png
│   └── audio_quality_charts.png
└── report/
    ├── dataset_separation_report.html
    └── dataset_readme.md
```

## BEATs TODO

`backend/app/pipeline/beats_embedder.py` intentionally keeps a stable BEATs-style interface while Phase 1 uses fallback log-mel embeddings. To integrate real BEATs later:

- Add BEATs config/checkpoint files under `backend/models/beats/`.
- Add optional Torch/BEATs dependencies.
- Replace `embed_feature()` internals without changing reducer, clusterer, exporter, or frontend code.

## Testing Checklist

- Start backend with `python run_backend.py`.
- Start frontend with `npm.cmd run dev`.
- Upload a valid ZIP and confirm dashboard stages reach `completed`.
- Confirm oversized uploads are rejected before extraction.
- Confirm ZIP entries with `../` paths are not extracted.
- Test a short non-silent file and verify it becomes one padded segment.
- Test a silent file and corrupt file; they should not crash the job.
- Confirm tiny datasets still produce UMAP coordinates and cluster labels.
- Open result plot/report/static URLs from the results page.
- Download `separated_audio_dataset.zip` and inspect the folder structure.
