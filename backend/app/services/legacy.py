"""Application service for legacy MVP records during the PostgreSQL transition."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..integrations.hypervisors import list_vms as observe_vms
from ..models.identity import User
from ..repositories import legacy as repository


def vms(db: Session) -> list[dict]:
    return observe_vms(repository.list_vms(db))


def run_vm_action(db: Session, actor: User, vm_id: str, action: str) -> dict:
    raise HTTPException(
        status_code=501,
        detail="VM lifecycle actions are not available in M03; no status is simulated or changed.",
    )


def alerts(db: Session, status: str = "all") -> list[dict]:
    return repository.list_alerts(db, status=status)


def acknowledge_alert(db: Session, actor: User, alert_id: int) -> dict:
    if not repository.has_alert(db, alert_id):
        raise HTTPException(status_code=404, detail="Alert was not found.")
    changed = repository.acknowledge_alert(db, alert_id)
    if changed:
        repository.write_legacy_audit(
            db, actor.username, "alert.acknowledge", str(alert_id), "Marked as acknowledged"
        )
    db.commit()
    return {"ok": True, "id": alert_id}


def ingest_alert(db: Session, alert) -> dict:
    created, alert_id = repository.insert_alert_if_new(
        db,
        {
            "source_key": f"wazuh:{alert.event_id}",
            "source": "Wazuh",
            "agent": alert.agent,
            "rule_id": alert.rule_id,
            "level": alert.level,
            "description": alert.description,
            "source_ip": alert.source_ip,
            "created_at": alert.timestamp,
            "status": "open",
        },
    )
    if alert_id is None:
        db.rollback()
        raise HTTPException(status_code=503, detail="Alert record could not be verified.")
    if created:
        repository.write_legacy_audit(
            db, "wazuh", "alert.ingest", str(alert_id), f"Rule {alert.rule_id}, level {alert.level}"
        )
    db.commit()
    return {"ok": True, "created": created, "id": alert_id}
