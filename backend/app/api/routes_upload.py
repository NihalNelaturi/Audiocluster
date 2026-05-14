from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.jobs.job_manager import get_job_dir
from app.jobs.status_store import status_store
from app.utils.file_utils import safe_extract_zip, safe_name, save_upload_file


router = APIRouter(prefix="/api/jobs", tags=["upload"])


@router.post("/{job_id}/upload")
async def upload_zip(job_id: str, file: UploadFile = File(...)):
    status = status_store.get(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found.")
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file.")
    job_dir = get_job_dir(job_id)
    upload_path = job_dir / "raw_upload" / safe_name(file.filename)
    saved = await save_upload_file(file, upload_path)
    safe_extract_zip(saved, job_dir / "raw_upload" / "extracted")
    status_store.set(job_id, status="uploaded", stage="uploaded", progress=1, upload_path=str(saved), error=None)
    return {"job_id": job_id, "status": "uploaded", "file_name": file.filename}
