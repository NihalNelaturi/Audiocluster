from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api.routes_jobs import router as jobs_router
from app.api.routes_results import router as results_router
from app.api.routes_upload import router as upload_router
from app.config import APP_NAME, DATA_DIR, JOBS_DIR, MODELS_DIR, OUTPUTS_DIR, UPLOADS_DIR


def create_app() -> FastAPI:
    for path in [DATA_DIR, UPLOADS_DIR, JOBS_DIR, OUTPUTS_DIR, MODELS_DIR]:
        path.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title=APP_NAME)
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
    @app.get("/health")
    def health():
        return {"status": "ok", "app": APP_NAME}

    @app.get("/static/jobs/{job_id}/{section}/{filename:path}")
    def static_job_file(job_id: str, section: str, filename: str):
        if section not in {"metadata", "visualizations", "report"}:
            raise HTTPException(status_code=404, detail="Static section not found.")
        base_dir = (JOBS_DIR / job_id / section).resolve()
        file_path = (base_dir / filename).resolve()
        if base_dir not in file_path.parents and file_path != base_dir:
            raise HTTPException(status_code=400, detail="Invalid static file path.")
        if not file_path.exists() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Static file not found.")
        return FileResponse(file_path)

    return app


app = create_app()
