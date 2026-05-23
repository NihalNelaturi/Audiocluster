from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.jobs.job_manager import JobManager
from app.pipeline.runner import run_pipeline

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
manager = JobManager()


@router.post("/create")
def create_job():
    job = manager.create_job()
    return {"job_id": job["job_id"], "status": job["status"]}


@router.post("/{job_id}/process")
def process_job(job_id: str, background_tasks: BackgroundTasks):
    try:
        job_dir = manager.require_job_dir(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    status = manager.status_store(job_id).read()
    if status.get("status") not in {"uploaded", "failed", "completed"}:
        raise HTTPException(status_code=409, detail="Job must be uploaded before processing.")
    background_tasks.add_task(run_pipeline, job_dir)
    return {"job_id": job_id, "status": "processing_started"}


@router.get("/{job_id}/status")
def get_status(job_id: str):
    try:
        return manager.status_store(job_id).read()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
