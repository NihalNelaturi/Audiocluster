from pathlib import Path
from urllib.parse import unquote

from fastapi import APIRouter, Header, HTTPException, Request, status

from app.jobs.job_manager import JobManager
from app.utils.file_utils import safe_extract_audio_zip, save_request_body_to_disk

router = APIRouter(prefix="/api/jobs", tags=["upload"])
manager = JobManager()


@router.post("/{job_id}/upload")
async def upload_dataset(job_id: str, request: Request, x_upload_filename: str = Header(default="raw_upload.zip")):
    upload_filename = Path(unquote(x_upload_filename)).name
    if not upload_filename or Path(upload_filename).suffix.lower() != ".zip":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please upload a .zip file.")

    try:
        job_dir = manager.require_job_dir(job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    store = manager.status_store(job_id)
    temp_zip = job_dir / "raw_upload.zip.part"
    final_zip = job_dir / "raw_upload.zip"
    try:
        bytes_written = await save_request_body_to_disk(request, temp_zip)
        temp_zip.replace(final_zip)
        extraction = safe_extract_audio_zip(final_zip, job_dir / "raw_upload")
        if extraction["extracted"] == 0:
            store.update("failed", error="ZIP contained no supported audio files.")
            raise HTTPException(status_code=400, detail="ZIP contained no supported audio files.")
        status_payload = store.update(
            "uploaded",
            details={"bytes_written": bytes_written, "upload_filename": upload_filename, **extraction},
        )
        return {"job_id": job_id, "status": status_payload, "extraction": extraction}
    except HTTPException:
        temp_zip.unlink(missing_ok=True)
        store.update("failed", error="Upload failed before extraction.")
        raise
    except Exception as exc:
        temp_zip.unlink(missing_ok=True)
        store.update("failed", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
