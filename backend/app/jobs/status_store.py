from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class StatusStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._statuses: dict[str, dict[str, Any]] = {}

    def create(self, job_id: str, job_dir: Path) -> dict[str, Any]:
        status = {
            "status": "created",
            "stage": "created",
            "progress": 0,
            "error": None,
            "created_at": self._now(),
            "updated_at": self._now(),
            "job_dir": str(job_dir),
        }
        return self.set(job_id, **status)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._statuses.get(job_id)

    def set(self, job_id: str, **updates: Any) -> dict[str, Any]:
        with self._lock:
            current = self._statuses.setdefault(job_id, {"job_id": job_id})
            current.update(updates)
            current["updated_at"] = self._now()
            job_dir = current.get("job_dir")
            snapshot = dict(current)
        if job_dir:
            path = Path(job_dir) / "metadata" / "status.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        return snapshot

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()


status_store = StatusStore()
