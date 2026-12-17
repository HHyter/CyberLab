import secrets
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...core.config import INGEST_TOKEN
from ...database.engine import get_session
from ...schemas.requests import AlertIngest
from ...services.legacy import acknowledge_alert as acknowledge
from ...services.legacy import alerts as list_alerts
from ...services.legacy import ingest_alert
from ..v1.dependencies import AuthContext, require_csrf, require_permission

router = APIRouter(prefix="/api/alerts")


def require_ingest_token(authorization: str | None = Header(default=None)) -> None:
    if not INGEST_TOKEN:
        raise HTTPException(status_code=503, detail="Wazuh ingest is not configured.")
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    if not secrets.compare_digest(supplied, INGEST_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid ingest token.")


@router.get("", dependencies=[Depends(require_permission("security:raw:read"))])
def alerts(
    status: Literal["open", "acknowledged", "all"] = Query(default="all"),
    db: Session = Depends(get_session),
):
    return {"items": list_alerts(db, status=status)}


@router.put(
    "/{alert_id}/acknowledge",
    dependencies=[Depends(require_csrf), Depends(require_permission("alerts:triage"))],
)
def acknowledge_alert(
    alert_id: int,
    context: AuthContext = Depends(require_permission("alerts:triage")),
    db: Session = Depends(get_session),
):
    return acknowledge(db, context.user, alert_id)


@router.post("/ingest", dependencies=[Depends(require_ingest_token)])
def ingest(alert: AlertIngest, db: Session = Depends(get_session)):
    try:
        return ingest_alert(db, alert)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Alert data is invalid.") from exc
