import platform

from fastapi import APIRouter

from ...core.config import MODE
from ...services.monitoring import windows_host_metrics

router = APIRouter(prefix="/api")


@router.get("/resources")
def resources():
    return {"scope": "host", "mode": MODE, "host": platform.node(), **windows_host_metrics()}
