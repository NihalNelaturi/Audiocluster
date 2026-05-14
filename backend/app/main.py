from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes_jobs import router as jobs_router
from app.api.routes_results import router as results_router
from app.api.routes_system import router as system_router
from app.api.routes_upload import router as upload_router
from app.config import JOBS_ROOT, ensure_runtime_dirs


ensure_runtime_dirs()

app = FastAPI(title="AudioCluster VAE Studio API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs_router)
app.include_router(upload_router)
app.include_router(results_router)
app.include_router(system_router)
app.mount("/static/jobs", StaticFiles(directory=str(JOBS_ROOT)), name="job-static")


@app.get("/")
def root():
    return {"name": "AudioCluster VAE Studio API", "status": "ok"}
