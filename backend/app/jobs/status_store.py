import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import STATUS_PROGRESS
from app.utils.file_utils import ensure_dir


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class StatusStore:
    def __init__(self, job_dir: Path):
        self.job_dir = job_dir
        self.path = job_dir / "status.json"

    def initialize(self, job_id: str) -> dict[str, Any]:
        status = {
            "job_id": job_id,
            "status": "created",
            "stage": "created",
            "progress": STATUS_PROGRESS["created"],
            "error": None,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "details": {},
        }
        self.write(status)
        return status

    def read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "status": "failed",
                "stage": "failed",
                "progress": 100,
                "error": "Job status file was not found.",
                "details": {},
            }
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, payload: dict[str, Any]) -> None:
        ensure_dir(self.job_dir)
        payload["updated_at"] = now_iso()
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def update(self, status: str, details: dict[str, Any] | None = None, error: str | None = None) -> dict[str, Any]:
        payload = self.read() if self.path.exists() else {}
        payload.update(
            {
                "status": status,
                "stage": status,
                "progress": STATUS_PROGRESS.get(status, payload.get("progress", 0)),
                "error": error,
            }
        )
        if details is not None:
            payload["details"] = {**payload.get("details", {}), **details}
        self.write(payload)
        return payload
