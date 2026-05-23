# BEATs Model Files

AudioCluster Studio can use real BEATs embeddings when the official BEATs source file and checkpoint are present. If anything is missing or fails to load, the pipeline automatically falls back to log-mel embeddings.

## Expected Files

Place the official BEATs Python source here:

```text
backend/models/beats/BEATs.py
```

Place the checkpoint here by default:

```text
backend/models/beats/BEATs_iter3_plus_AS2M_finetuned_on_AS2M_cpt2.pt
```

The checkpoint path is configured in:

```text
backend/app/config.py
BEATS_CHECKPOINT_PATH
```

If you use a different checkpoint filename, update `BEATS_CHECKPOINT_PATH`.

## Device Notes

`BEATS_DEVICE = "auto"` uses CUDA when `torch.cuda.is_available()` is true, otherwise CPU. CPU works but can be slow on large datasets. Progress is logged during embedding generation so long runs do not look frozen.

## Modes

`EMBEDDING_MODE` supports:

- `"auto"`: use BEATs only when source and checkpoint files exist, otherwise fallback.
- `"beats"`: try BEATs first and fallback on failure.
- `"fallback"`: skip BEATs and use log-mel embeddings.

The job writes `metadata/embedding_metadata.json` with the selected mode, device, fallback reason, and timing.

## How to enable real BEATs

### Step 1: install backend requirements

```powershell
cd backend
pip install -r requirements.txt
```

### Step 2: run setup script

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_beats.ps1
```

This downloads:

```text
backend/models/beats/BEATs.py
backend/models/beats/backbone.py
backend/models/beats/modules.py
```

### Step 3: manually place checkpoint if not downloaded

Place the checkpoint here:

```text
backend\models\beats\BEATs_iter3_plus_AS2M_finetuned_on_AS2M_cpt2.pt
```

You can optionally pass a checkpoint URL:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_beats.ps1 -CheckpointUrl "https://example.com/checkpoint.pt"
```

### Step 4: verify setup

```powershell
python .\scripts\verify_beats_setup.py
```

### Step 5: run real BEATs smoke test

Run this only after the checkpoint exists:

```powershell
python .\scripts\test_beats_embedding.py
```

### Step 6: run backend

```powershell
python run_backend.py
```

## Success condition

For real BEATs, `embedding_metadata.json` should show:

```json
"embedding_source": "beats",
"fallback_used": false
```

## Fallback condition

If the checkpoint or source files are missing, the app still works using:

```json
"embedding_source": "fallback_log_mel"
```
