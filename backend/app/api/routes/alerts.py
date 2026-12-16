import secrets
import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from ...core.config import INGEST_TOKEN
from ...core.database import db_session, record_audit
from ...schemas.requests import AlertIngest

router = APIRouter(prefix="/api/alerts")


def require_ingest_token(authorization: str | None = Header(default=None)) -> None:
    if not INGEST_TOKEN:
        raise HTTPException(status_code=503, detail="Chưa cấu hình CYBERLAB_INGEST_TOKEN")
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    if not secrets.compare_digest(supplied, INGEST_TOKEN):
        raise HTTPException(status_code=401, detail="Token không hợp lệ")


@router.get("")
def alerts(status: Literal["open", "acknowledged", "all"] = Query(default="all")):
    with db_session() as db:
        if status == "all":
            rows = db.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT 300")
        else:
            rows = db.execute("SELECT * FROM alerts WHERE status=? ORDER BY created_at DESC LIMIT 300", (status,))
        return {"items": [dict(row) for row in rows]}


@router.put("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int):
    with db_session() as db:
        cursor = db.execute("UPDATE alerts SET status='acknowledged' WHERE id=? AND status='open'", (alert_id,))
        updated = cursor.rowcount > 0
        exists = db.execute("SELECT 1 FROM alerts WHERE id=?", (alert_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Không tìm thấy cảnh báo")
    if updated:
        record_audit("operator", "alert.acknowledge", str(alert_id), "Đánh dấu đã tiếp nhận")
    return {"ok": True, "id": alert_id}


@router.post("/ingest", dependencies=[Depends(require_ingest_token)])
def ingest_alert(alert: AlertIngest):
    try:
        with db_session() as db:
            cursor = db.execute(
                """INSERT OR IGNORE INTO alerts
                (source_key,source,agent,rule_id,level,description,source_ip,created_at,status)
                VALUES (?,?,?,?,?,?,?,?, 'open')""",
                (
                    f"wazuh:{alert.event_id}", "Wazuh", alert.agent, alert.rule_id,
                    alert.level, alert.description, alert.source_ip, alert.timestamp,
                ),
            )
            created = cursor.rowcount > 0
            row = db.execute("SELECT id FROM alerts WHERE source_key=?", (f"wazuh:{alert.event_id}",)).fetchone()
        if created:
            record_audit("wazuh", "alert.ingest", str(row["id"]), f"Rule {alert.rule_id}, level {alert.level}")
        return {"ok": True, "created": created, "id": row["id"]}
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail="Dữ liệu cảnh báo không hợp lệ") from exc
