from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import MAX_UPLOAD_BYTES


def ensure_dir(path: str | Path) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_name(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in Path(name).name) or "file"


async def save_upload_file(upload: UploadFile, destination: Path, max_bytes: int = MAX_UPLOAD_BYTES) -> Path:
    ensure_dir(destination.parent)
    total = 0
    with destination.open("wb") as handle:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                handle.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="Upload exceeds the 2GB maximum size.")
            handle.write(chunk)
    return destination


def safe_extract_zip(zip_path: Path, destination: Path) -> list[Path]:
    ensure_dir(destination)
    extracted: list[Path] = []
    root = destination.resolve()
    try:
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue
                target = (destination / member.filename).resolve()
                if root not in target.parents and target != root:
                    raise HTTPException(status_code=400, detail=f"Unsafe ZIP member path: {member.filename}")
                ensure_dir(target.parent)
                with archive.open(member) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted.append(target)
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid ZIP archive.") from exc
    return extracted
