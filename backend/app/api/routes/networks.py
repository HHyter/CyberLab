from fastapi import APIRouter, Depends

from ...core.config import CONFIG_DIR
from ...core.database import read_json
from ..v1.dependencies import require_permission

router = APIRouter(prefix="/api")


@router.get("/networks", dependencies=[Depends(require_permission("inventory:read"))])
def networks():
    return read_json(
        CONFIG_DIR / "lab_networks.json",
        {
            "source": "unknown",
            "uplink": {},
            "host": {},
            "items": [],
            "notice": "No topology configuration is available.",
        },
    )
