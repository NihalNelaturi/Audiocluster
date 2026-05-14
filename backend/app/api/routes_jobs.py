from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.jobs.job_manager import create_job, get_job_dir
from app.jobs.status_store import status_store
from app.pipeline.runner import run_job


router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/create")
def create_job_route():
    return create_job()


@router.post("/{job_id}/process")
def process_job(job_id: str, background_tasks: BackgroundTasks):
    status = status_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found.")
    if status.get("status") not in {"uploaded", "failed", "created"}:
        raise HTTPException(status_code=409, detail=f"Job is already {status.get('status')}.")
    job_dir = get_job_dir(job_id)
    background_tasks.add_task(run_job, job_id, job_dir)
    status_store.set(job_id, status="queued", stage="uploaded", progress=1, error=None)
    return {"job_id": job_id, "status": "queued"}


@router.get("/{job_id}/status")
def get_status(job_id: str):
    status = status_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found.")
    return status
