from __future__ import annotations

from fastapi import APIRouter

from app.config import get_config
from app.pipeline.vae_embedder import get_model_info


router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/model")
def model_info():
    return get_model_info(get_config())
