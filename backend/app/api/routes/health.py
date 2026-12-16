import platform

from fastapi import APIRouter

from ...core.config import MODE
from ...core.database import utc_now

router = APIRouter()


@router.get("/")
def root():
    return {"name": "CyberLab Manager API", "docs": "/docs", "health": "/api/health", "mode": MODE}


@router.get("/api/health")
def health():
    return {"status": "ok", "mode": MODE, "time": utc_now(), "host": platform.node()}
