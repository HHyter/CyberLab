import platform

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...repositories.legacy import alert_counts, recent_alerts
from ...services.legacy import vms as get_vms
from ...services.monitoring import windows_host_metrics
from ..v1.dependencies import require_permission

router = APIRouter(prefix="/api")


@router.get("/dashboard", dependencies=[Depends(require_permission("inventory:read"))])
def dashboard(db: Session = Depends(get_session)):
    vms = get_vms(db)
    alert_count, total_alerts = alert_counts(db)
    latest_alerts = recent_alerts(db)
    counts = {
        "total": len(vms),
        "running": sum(vm["state"].casefold() in {"running", "poweron"} for vm in vms),
        "stopped": sum(vm["state"].casefold() in {"poweredoff", "stopped", "poweroff"} for vm in vms),
    }
    return {
        "source": "PostgreSQL", "host": platform.node(), "vms": counts,
        "alerts_open": alert_count, "alerts_total": total_alerts,
        "resources": windows_host_metrics(), "recent_alerts": latest_alerts,
    }
