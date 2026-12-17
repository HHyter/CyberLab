from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...repositories.legacy import list_legacy_audit
from ..v1.dependencies import require_permission

router = APIRouter(prefix="/api")


@router.get("/audit-logs", dependencies=[Depends(require_permission("audit:read"))])
def audit_logs(db: Session = Depends(get_session)):
    return {"items": list_legacy_audit(db)}
