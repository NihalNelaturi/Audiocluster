from __future__ import annotations

import uuid
from pathlib import Path

from app.config import JOBS_ROOT
from app.jobs.status_store import status_store
from app.utils.file_utils import ensure_dir


JOB_SUBDIRS = [
    "raw_upload",
    "standardized",
    "segments",
    "spectrograms",
    "embeddings",
    "clusters",
    "metadata",
    "visualizations",
    "report",
    "output_zip",
]


def create_job() -> dict:
    job_id = uuid.uuid4().hex[:12]
    job_dir = JOBS_ROOT / job_id
    for subdir in JOB_SUBDIRS:
        ensure_dir(job_dir / subdir)
    return status_store.create(job_id, job_dir)


def get_job_dir(job_id: str) -> Path:
    status = status_store.get(job_id)
    if status and status.get("job_dir"):
        return Path(status["job_dir"])
    return JOBS_ROOT / job_id
