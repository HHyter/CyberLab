"""Manual experiment metadata; this module never invokes hypervisor or guest actions."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.identity import User
from ..models.security import AttackScenario, SimulationAlert, SimulationResult, SimulationSession
from ..repositories import simulations as repository
from ..repositories.auth import write_auth_audit


class SimulationError(ValueError):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


def list_scenarios(db: Session, *, include_disabled: bool) -> list[AttackScenario]:
    return repository.scenarios(db, include_disabled=include_disabled)


def create_scenario(db: Session, actor: User, values: dict[str, Any], request_id: str | None) -> AttackScenario:
    scenario = AttackScenario(**values)
    db.add(scenario)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise SimulationError(409, "scenario_conflict", "A scenario with that code already exists.") from exc
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.scenario.create", entity_type="attack_scenario",
        entity_id=str(scenario.id), result="success", details={"code": scenario.code}, request_id=request_id,
    )
    db.commit()
    return scenario


def update_scenario(
    db: Session, actor: User, scenario_id: int, values: dict[str, Any], request_id: str | None
) -> AttackScenario:
    scenario = repository.scenario_by_id(db, scenario_id, lock=True)
    if scenario is None:
        raise SimulationError(404, "not_found", "The scenario was not found.")
    changed = sorted(key for key, value in values.items() if value is not None and getattr(scenario, key) != value)
    for key in changed:
        setattr(scenario, key, values[key])
    if changed:
        scenario.updated_at = datetime.now(UTC)
        write_auth_audit(
            db, actor_id=actor.id, action="simulation.scenario.update", entity_type="attack_scenario",
            entity_id=str(scenario.id), result="success", details={"changed_fields": changed}, request_id=request_id,
        )
    db.commit()
    return scenario


def create_session(
    db: Session, actor: User, values: dict[str, int], request_id: str | None
) -> SimulationSession:
    scenario = repository.scenario_by_id(db, values["scenario_id"])
    if scenario is None or not scenario.enabled:
        raise SimulationError(422, "scenario_unavailable", "The selected scenario is unavailable.")
    source = repository.vm_by_id(db, values["source_vm_id"])
    target = repository.vm_by_id(db, values["target_vm_id"])
    if source is None or target is None or source.archived_at is not None or target.archived_at is not None:
        raise SimulationError(422, "vm_unavailable", "Select two active virtual machine records.")
    if source.id == target.id:
        raise SimulationError(422, "invalid_target", "Source and target VMs must be different.")
    simulation = SimulationSession(
        scenario_id=scenario.id,
        user_id=actor.id,
        source_vm_id=source.id,
        target_vm_id=target.id,
        status="planned",
    )
    db.add(simulation)
    db.flush()
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.create", entity_type="simulation",
        entity_id=str(simulation.id), result="success",
        details={"scenario_id": scenario.id, "source_vm_id": source.id, "target_vm_id": target.id},
        request_id=request_id,
    )
    db.commit()
    return repository.session_by_id(db, simulation.id) or simulation


def list_sessions(db: Session, *, page: int, page_size: int, owner_id: int | None):
    return repository.sessions_page(db, offset=(page - 1) * page_size, limit=page_size, user_id=owner_id)


def get_session(db: Session, session_id: int, *, owner_id: int | None) -> SimulationSession:
    simulation = repository.session_by_id(db, session_id)
    if simulation is None or (owner_id is not None and simulation.user_id != owner_id):
        raise SimulationError(404, "not_found", "The simulation was not found.")
    return simulation


def start_session(db: Session, actor: User, session_id: int, request_id: str | None) -> SimulationSession:
    simulation = repository.session_by_id(db, session_id, lock=True)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status != "planned":
        raise SimulationError(409, "invalid_transition", "Only a planned simulation can be started.")
    scenario = repository.scenario_by_id(db, simulation.scenario_id, lock=True)
    if scenario is None or not scenario.enabled:
        raise SimulationError(409, "scenario_unavailable", "The scenario is disabled and cannot be started.")
    simulation.status = "running"
    simulation.started_at = datetime.now(UTC)
    simulation.updated_at = simulation.started_at
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.start", entity_type="simulation",
        entity_id=str(simulation.id), result="success", details={"target_vm_id": simulation.target_vm_id},
        request_id=request_id,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SimulationError(409, "target_busy", "Another simulation is already running for this target VM.") from exc
    return repository.session_by_id(db, session_id) or simulation


def finish_session(
    db: Session, actor: User, session_id: int, values: dict[str, Any], request_id: str | None
) -> SimulationSession:
    simulation = repository.session_by_id(db, session_id, lock=True)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status != "running":
        raise SimulationError(409, "invalid_transition", "Only a running simulation can be completed.")
    result_values = values or {"detected": None, "detection_latency_ms": None, "notification_latency_ms": None, "evidence_source": "unknown", "notes": None}
    result = SimulationResult(session_id=simulation.id, **result_values)
    simulation.result = result
    now = datetime.now(UTC)
    simulation.status = "completed"
    simulation.ended_at = now
    simulation.updated_at = now
    db.add(result)
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.finish", entity_type="simulation",
        entity_id=str(simulation.id), result="success",
        details={"evidence_source": result.evidence_source, "detected": result.detected}, request_id=request_id,
    )
    db.commit()
    return repository.session_by_id(db, session_id) or simulation


def cancel_session(db: Session, actor: User, session_id: int, request_id: str | None) -> SimulationSession:
    simulation = repository.session_by_id(db, session_id, lock=True)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status == "cancelled":
        return simulation
    if simulation.status == "completed":
        raise SimulationError(409, "invalid_transition", "A completed simulation cannot be cancelled.")
    now = datetime.now(UTC)
    simulation.status = "cancelled"
    simulation.ended_at = now
    simulation.updated_at = now
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.cancel", entity_type="simulation",
        entity_id=str(simulation.id), result="success", details={"previous_status": "planned_or_running"},
        request_id=request_id,
    )
    db.commit()
    return repository.session_by_id(db, session_id) or simulation


def link_alert(
    db: Session, actor: User, session_id: int, alert_id: int, match_method: str, reason: str, request_id: str | None
) -> SimulationAlert:
    simulation = repository.session_by_id(db, session_id, lock=True)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status not in {"running", "completed"}:
        raise SimulationError(409, "invalid_transition", "Evidence can only be linked to a running or completed simulation.")
    if repository.alert_by_id(db, alert_id) is None:
        raise SimulationError(404, "alert_not_found", "The security alert was not found.")
    if repository.alert_link(db, session_id, alert_id) is not None:
        raise SimulationError(409, "already_linked", "The alert is already linked to this simulation.")
    association = SimulationAlert(
        session_id=session_id, alert_id=alert_id, match_method=match_method, match_reason=reason,
        linked_by=actor.id,
    )
    db.add(association)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise SimulationError(409, "already_linked", "The alert is already linked to this simulation.") from exc
    write_auth_audit(
        db, actor_id=actor.id, action="simulation.alert.link", entity_type="simulation",
        entity_id=str(session_id), result="success",
        details={"alert_id": alert_id, "match_method": match_method}, request_id=request_id,
    )
    db.commit()
    return association
