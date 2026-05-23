import shutil
import zipfile
from pathlib import Path
from typing import Iterable

from fastapi import HTTPException, Request, UploadFile, status

from app.config import (
    JOB_SUBDIRS,
    MAX_UPLOAD_BYTES,
    SUPPORTED_AUDIO_EXTENSIONS,
    UPLOAD_CHUNK_SIZE,
)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def create_job_dirs(job_dir: Path) -> None:
    ensure_dir(job_dir)
    for subdir in JOB_SUBDIRS:
        ensure_dir(job_dir / subdir)


def clean_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    ensure_dir(path)


def list_files(root: Path, extensions: Iterable[str]) -> list[Path]:
    ext_set = {ext.lower() for ext in extensions}
    return [path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in ext_set]


async def save_upload_to_disk(upload: UploadFile, destination: Path) -> int:
    ensure_dir(destination.parent)
    total_bytes = 0
    try:
        with destination.open("wb") as handle:
            while True:
                chunk = await upload.read(UPLOAD_CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_BYTES:
                    handle.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Upload exceeds MAX_UPLOAD_SIZE_MB=2048.",
                    )
                handle.write(chunk)
    finally:
        await upload.close()
    return total_bytes


async def save_request_body_to_disk(request: Request, destination: Path) -> int:
    ensure_dir(destination.parent)
    total_bytes = 0
    with destination.open("wb") as handle:
        async for chunk in request.stream():
            if not chunk:
                continue
            total_bytes += len(chunk)
            if total_bytes > MAX_UPLOAD_BYTES:
                handle.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Upload exceeds MAX_UPLOAD_SIZE_MB=2048.",
                )
            handle.write(chunk)
    return total_bytes


def is_safe_child(parent: Path, candidate: Path) -> bool:
    parent_resolved = parent.resolve()
    candidate_resolved = candidate.resolve()
    return candidate_resolved == parent_resolved or parent_resolved in candidate_resolved.parents


def safe_extract_audio_zip(zip_path: Path, destination: Path) -> dict:
    clean_directory(destination)
    extracted = 0
    skipped = 0
    rejected = 0

    if not zipfile.is_zipfile(zip_path):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is not a valid ZIP.")

    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                rejected += 1
                continue
            if member_path.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
                skipped += 1
                continue

            target = destination / member_path
            if not is_safe_child(destination, target):
                rejected += 1
                continue

            ensure_dir(target.parent)
            with archive.open(member) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            extracted += 1

    return {"extracted": extracted, "skipped": skipped, "rejected": rejected}


def copy_tree_contents(source: Path, destination: Path) -> None:
    ensure_dir(destination)
    if not source.exists():
        return
    for item in source.iterdir():
        target = destination / item.name
        if item.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
