import uuid
from pathlib import Path
from typing import Any

from app.config import JOBS_DIR
from app.jobs.status_store import StatusStore
from app.utils.file_utils import create_job_dirs


class JobManager:
    def __init__(self, jobs_dir: Path = JOBS_DIR):
        self.jobs_dir = jobs_dir

    def create_job(self) -> dict[str, Any]:
        job_id = uuid.uuid4().hex[:12]
        job_dir = self.job_dir(job_id)
        create_job_dirs(job_dir)
        status = StatusStore(job_dir).initialize(job_id)
        return {"job_id": job_id, "job_dir": job_dir, "status": status}

    def job_dir(self, job_id: str) -> Path:
        return self.jobs_dir / job_id

    def require_job_dir(self, job_id: str) -> Path:
        job_dir = self.job_dir(job_id)
        if not job_dir.exists():
            raise FileNotFoundError(f"Job not found: {job_id}")
        return job_dir

    def status_store(self, job_id: str) -> StatusStore:
        return StatusStore(self.require_job_dir(job_id))
