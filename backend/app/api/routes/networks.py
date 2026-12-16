from fastapi import APIRouter

from ...core.config import CONFIG_DIR
from ...core.database import read_json

router = APIRouter(prefix="/api")


@router.get("/networks")
def networks():
    return read_json(CONFIG_DIR / "lab_networks.json", {"uplink": {}, "host": {}, "items": [], "notice": ""})
