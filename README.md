# AudioCluster VAE WebApp

Local frontend and backend around the finalized AudioCluster VAE model. This is separate from the existing BEATs web app and does not train the VAE during normal use.

## Model

The backend expects the trained checkpoint here:

```text
backend/models/checkpoints/best_vae.pt
```

This repository includes the finalized VAE checkpoint so the local app can run inference after dependencies are installed.

The bundled backend config is:

```text
backend/configs/vae_config_experiment_b_refined.yaml
```

Embeddings are generated from the VAE encoder `mu` vector, then clustered with PCA -> UMAP -> HDBSCAN using the refined settings.

## Backend

```powershell
cd backend
pip install -r requirements.txt
python run_backend.py
```

Backend URL:

```text
http://localhost:8000
```

Confirm checkpoint status:

```powershell
Invoke-WebRequest http://localhost:8000/api/system/model
```

If the checkpoint is missing, place it at:

```text
backend/models/checkpoints/best_vae.pt
```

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

The frontend reads the backend URL from:

```text
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

Copy `frontend/.env.example` to `frontend/.env.local` if you need to override it.

## Workflow

1. Open `http://localhost:3000`.
2. Upload a ZIP containing audio files.
3. Start processing.
4. Monitor the job dashboard.
5. Review results, plots, cluster cards, and downloads.

## Outputs

Each job writes to:

```text
backend/data/jobs/{job_id}/
```

The downloadable ZIP contains:

```text
separated_audio_dataset/
├── clusters/
├── metadata/
├── visualizations/
└── report/
```

Runtime job data, uploads, outputs, caches, and local environment files are intentionally ignored by Git.

## Interpreting Clusters

Cluster names are unsupervised and sorted by size. `cluster_00` is the largest non-noise cluster. `uncertain_noise` contains segments HDBSCAN did not confidently assign to a dense cluster, plus any small clusters merged by the refined configuration.

## VAE vs BEATs

This app uses your trained convolutional VAE over log-mel spectrograms. It does not use BEATs embeddings or supervised labels. BEATs may provide stronger semantic audio representations, while this VAE pipeline is a lightweight unsupervised experiment designed for local exploratory grouping.
