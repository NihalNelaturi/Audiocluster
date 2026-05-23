# Backend Scripts

These scripts help set up and verify real BEATs support for AudioCluster Studio on Windows.

## setup_beats.ps1

Downloads official Microsoft UniLM BEATs source files into:

```text
backend/models/beats/
```

It does not download the checkpoint unless you pass `-CheckpointUrl`.

## verify_beats_setup.py

Checks:

- Torch import
- torchaudio import
- CUDA availability
- required BEATs source files
- BEATs.py dynamic import
- `BEATsConfig` and `BEATs` symbols
- checkpoint presence

The checkpoint may be missing and verification can still pass if source files and Torch are valid.

## test_beats_embedding.py

Creates a tiny temporary job and runs the real embedding entrypoint. It passes only when real BEATs is active. If fallback is used, it exits with code `2`.
