import platform

from fastapi import APIRouter, Depends

from ...services.monitoring import windows_host_metrics
from ..v1.dependencies import require_permission

router = APIRouter(prefix="/api")


@router.get("/resources", dependencies=[Depends(require_permission("inventory:read"))])
def resources():
    return {"scope": "host", "source": "Windows host", "host": platform.node(), **windows_host_metrics()}
