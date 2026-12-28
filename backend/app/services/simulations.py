"""Manual experiment metadata; this module never invokes hypervisor or guest actions."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.identity import User
from ..models.security import AttackScenario, SecurityAlert, SimulationAlert, SimulationResult, SimulationSession
from ..repositories import simulations as repository
from ..repositories.auth import write_auth_audit


class SimulationError(ValueError):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


SimulationMatchSignal = Literal["target_agent_asset", "source_target_asset_ips"]


@dataclass(frozen=True, slots=True)
class AlertSuggestion:
    alert: SecurityAlert
    signals: tuple[SimulationMatchSignal, ...]
    reason: str


def _elapsed_milliseconds(later: datetime | None, earlier: datetime | None) -> int | None:
    if (
        later is None
        or earlier is None
        or later.tzinfo is None
        or earlier.tzinfo is None
        or later.utcoffset() is None
        or earlier.utcoffset() is None
    ):
        return None
    delta = later - earlier
    if delta.total_seconds() < 0:
        return None
    return delta.days * 86_400_000 + delta.seconds * 1_000 + delta.microseconds // 1_000


def _confirmed_alert_order(item: SimulationAlert) -> tuple[datetime, int]:
    event_at = item.alert.event_at
    if event_at is None:
        raise ValueError("Confirmed simulation evidence must have a source event timestamp.")
    return event_at, item.alert.id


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


def alert_suggestions(db: Session, session_id: int) -> list[AlertSuggestion]:
    simulation = repository.session_by_id(db, session_id)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status not in {"running", "completed"}:
        return []

    suggestions: list[AlertSuggestion] = []
    for alert, target_agent_match, endpoint_pair_match in repository.alert_candidates(
        db, simulation, now=datetime.now(UTC)
    ):
        signals: list[SimulationMatchSignal] = []
        reasons: list[str] = []
        if target_agent_match:
            signals.append("target_agent_asset")
            reasons.append("Wazuh Agent is linked to the target VM asset")
        if endpoint_pair_match:
            signals.append("source_target_asset_ips")
            reasons.append("event source and target IPs match the linked VM assets")
        if signals:
            suggestions.append(
                AlertSuggestion(
                    alert=alert,
                    signals=tuple(signals),
                    reason=f"Event time is inside the session; {', and '.join(reasons)}.",
                )
            )
    return suggestions


def confirm_alert_suggestion(
    db: Session, actor: User, session_id: int, alert_id: int, request_id: str | None
) -> SimulationAlert:
    simulation = repository.session_by_id(db, session_id, lock=True)
    if simulation is None:
        raise SimulationError(404, "not_found", "The simulation was not found.")
    if simulation.status not in {"running", "completed"}:
        raise SimulationError(409, "invalid_transition", "Evidence can only be confirmed for a running or completed simulation.")
    if repository.alert_link(db, session_id, alert_id) is not None:
        raise SimulationError(409, "already_linked", "The alert is already linked to this simulation.")

    candidate = next(
        (item for item in alert_suggestions(db, session_id) if item.alert.id == alert_id),
        None,
    )
    if candidate is None:
        raise SimulationError(
            409,
            "alert_not_suggested",
            "The alert no longer matches this session's time and linked VM identity evidence.",
        )

    association = SimulationAlert(
        session_id=session_id,
        alert_id=alert_id,
        match_method="confirmed_source",
        match_reason=candidate.reason,
        linked_by=actor.id,
    )
    db.add(association)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise SimulationError(409, "already_linked", "The alert is already linked to this simulation.") from exc
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="simulation.alert.confirm",
        entity_type="simulation",
        entity_id=str(session_id),
        result="success",
        details={"alert_id": alert_id, "match_signals": list(candidate.signals)},
        request_id=request_id,
    )
    db.commit()
    return repository.alert_link(db, session_id, alert_id) or association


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
    if result_values.get("evidence_source") == "manual":
        now = datetime.now(UTC)
        start = simulation.started_at
        has_timestamped_manual_evidence = start is not None and any(
            item.match_method == "manual"
            and item.alert.event_at is not None
            and start <= item.alert.event_at <= now
            for item in simulation.alerts
        )
        if not has_timestamped_manual_evidence:
            raise SimulationError(
                409,
                "timestamped_manual_evidence_required",
                "Manually link an alert with a known event time inside this session, or finish with an unknown result.",
            )
    if result_values.get("evidence_source") == "correlated_alert":
        confirmed_alerts = [
            item for item in simulation.alerts
            if item.match_method == "confirmed_source" and item.alert.event_at is not None
        ]
        confirmed_alert = min(
            confirmed_alerts,
            key=_confirmed_alert_order,
            default=None,
        )
        if confirmed_alert is None:
            raise SimulationError(
                409,
                "confirmed_alert_required",
                "Confirm a time and asset matched alert before recording correlated detection evidence.",
            )
        result_values = dict(result_values)
        event_at = confirmed_alert.alert.event_at
        result_values["detection_latency_ms"] = _elapsed_milliseconds(event_at, simulation.started_at)
        notification_at = repository.first_notification_at(db, confirmed_alert.alert_id)
        result_values["notification_latency_ms"] = _elapsed_milliseconds(notification_at, event_at)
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
