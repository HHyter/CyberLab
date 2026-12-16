from fastapi import APIRouter

from ...core.database import db_session

router = APIRouter(prefix="/api")


@router.get("/audit-logs")
def audit_logs():
    with db_session() as db:
        rows = db.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 300")
        return {"items": [dict(row) for row in rows]}
