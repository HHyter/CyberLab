import platform

from fastapi import APIRouter

from ...core.config import MODE
from ...core.database import db_session
from ...integrations.hypervisors import list_vms
from ...services.monitoring import windows_host_metrics

router = APIRouter(prefix="/api")


@router.get("/dashboard")
def dashboard():
    vms = list_vms()
    with db_session() as db:
        alert_count = db.execute("SELECT COUNT(*) FROM alerts WHERE status='open'").fetchone()[0]
        total_alerts = db.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        recent_alerts = [dict(row) for row in db.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT 5")]
    counts = {
        "total": len(vms),
        "running": sum(vm["state"].casefold() in {"running", "poweron"} for vm in vms),
        "stopped": sum(vm["state"].casefold() in {"poweredoff", "stopped", "poweroff"} for vm in vms),
    }
    return {
        "mode": MODE, "host": platform.node(), "vms": counts,
        "alerts_open": alert_count, "alerts_total": total_alerts,
        "resources": windows_host_metrics(), "recent_alerts": recent_alerts,
    }
