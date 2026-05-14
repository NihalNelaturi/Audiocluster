from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import torch
import yaml


BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = BACKEND_ROOT / "app"
DATA_ROOT = BACKEND_ROOT / "data"
JOBS_ROOT = DATA_ROOT / "jobs"
UPLOADS_ROOT = DATA_ROOT / "uploads"
OUTPUTS_ROOT = DATA_ROOT / "outputs"
CONFIG_PATH = BACKEND_ROOT / "configs" / "vae_config_experiment_b_refined.yaml"
MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024


def resolve_backend_path(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else BACKEND_ROOT / path


@lru_cache(maxsize=1)
def get_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    config.setdefault("experiment", {})
    config["experiment"].setdefault("config_name", CONFIG_PATH.stem)
    return config


def resolve_device() -> torch.device:
    setting = get_config().get("vae", {}).get("device", "auto")
    if setting == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if setting == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return torch.device(setting)


def get_checkpoint_path() -> Path:
    return resolve_backend_path(get_config()["vae"]["checkpoint_path"])


def ensure_runtime_dirs() -> None:
    for path in [JOBS_ROOT, UPLOADS_ROOT, OUTPUTS_ROOT]:
        path.mkdir(parents=True, exist_ok=True)
