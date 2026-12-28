"""REST endpoints for safe, metadata-only simulation workflows."""

from collections.abc import Mapping
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...models.security import AttackScenario, SimulationAlert, SimulationSession
from ...repositories import simulations as repository
from ...schemas.simulations import (
    ScenarioCreate,
    ScenarioUpdate,
    SimulationAlertConfirm,
    SimulationAlertLinkCreate,
    SimulationAlertRead,
    SimulationAlertSuggestionRead,
    SimulationCreate,
    SimulationFinish,
    SimulationPage,
    SimulationRead,
    SimulationResultRead,
    SimulationScenarioRead,
)
from ...services import simulations as service
from ...services.auth import permission_codes
from .dependencies import AuthAPIError, AuthContext, get_auth_context, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1", tags=["simulations"])


def _scenario_read(row: AttackScenario) -> SimulationScenarioRead:
    return SimulationScenarioRead(
        id=row.id, code=row.code, title=row.title, description=row.description,
        expected_signal=row.expected_signal, enabled=row.enabled,
    )


def _read(
    row: SimulationSession,
    notification_times: Mapping[int, datetime] | None = None,
) -> SimulationRead:
    first_notifications = notification_times or {}
    return SimulationRead(
        id=row.id,
        scenario_id=row.scenario_id,
        scenario_title=row.scenario.title,
        user_id=row.user_id,
        status=row.status,  # type: ignore[arg-type]
        source_vm_id=row.source_vm_id,
        source_vm_name=row.source_vm.name,
        target_vm_id=row.target_vm_id,
        target_vm_name=row.target_vm.name,
        started_at=row.started_at,
        ended_at=row.ended_at,
        created_at=row.created_at,
        alerts=[
            SimulationAlertRead(
                alert_id=link.alert_id,
                rule_id=link.alert.rule_id,
                severity=link.alert.severity,
                event_at=link.alert.event_at,
                notification_at=first_notifications.get(link.alert_id),
                match_method=link.match_method,
                match_reason=link.match_reason,
                linked_at=link.created_at,
            )
            for link in row.alerts
        ],
        result=(
            SimulationResultRead(
                detected=row.result.detected,
                detection_latency_ms=row.result.detection_latency_ms,
                notification_latency_ms=row.result.notification_latency_ms,
                evidence_source=row.result.evidence_source,
                notes=row.result.notes,
            )
            if row.result is not None else None
        ),
    )


def _read_with_notifications(db: Session, row: SimulationSession) -> SimulationRead:
    alert_ids = [link.alert_id for link in row.alerts]
    return _read(row, repository.notification_times_by_alert_ids(db, alert_ids))


def _suggestion_read(item: service.AlertSuggestion) -> SimulationAlertSuggestionRead:
    if item.alert.event_at is None:
        raise RuntimeError("The alert suggestion must have an event timestamp.")
    return SimulationAlertSuggestionRead(
        alert_id=item.alert.id,
        rule_id=item.alert.rule_id,
        severity=item.alert.severity,
        event_at=item.alert.event_at,
        agent_name=item.alert.agent_name,
        match_signals=list(item.signals),
        match_reason=item.reason,
    )


def _map_error(exc: service.SimulationError) -> AuthAPIError:
    return AuthAPIError(exc.status_code, exc.code, exc.message)


def _can_manage(context: AuthContext) -> bool:
    return "simulations:manage" in permission_codes(context.user)


@router.get("/scenarios", response_model=list[SimulationScenarioRead])
def list_scenarios(
    context: AuthContext = Depends(require_permission("security:summary:read")),
    db: Session = Depends(get_session),
) -> list[SimulationScenarioRead]:
    return [_scenario_read(row) for row in service.list_scenarios(db, include_disabled=_can_manage(context))]


@router.post("/scenarios", response_model=SimulationScenarioRead, status_code=201)
def create_scenario(
    payload: ScenarioCreate,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationScenarioRead:
    try:
        return _scenario_read(service.create_scenario(db, context.user, payload.model_dump(), request_id_value))
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.patch("/scenarios/{scenario_id}", response_model=SimulationScenarioRead)
def update_scenario(
    scenario_id: int,
    payload: ScenarioUpdate,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationScenarioRead:
    try:
        row = service.update_scenario(db, context.user, scenario_id, payload.model_dump(exclude_unset=True), request_id_value)
        return _scenario_read(row)
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.get("/simulations", response_model=SimulationPage)
def list_simulations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_session),
) -> SimulationPage:
    permissions = permission_codes(context.user)
    if "simulations:manage" not in permissions and "security:summary:read" not in permissions:
        raise AuthAPIError(403, "forbidden", "You do not have permission to view simulations.")
    owner_id = None if "simulations:manage" in permissions else context.user.id
    rows, total = service.list_sessions(db, page=page, page_size=page_size, owner_id=owner_id)
    alert_ids = [link.alert_id for row in rows for link in row.alerts]
    notification_times = repository.notification_times_by_alert_ids(db, alert_ids)
    return SimulationPage(
        items=[_read(row, notification_times) for row in rows], total=total, page=page, page_size=page_size
    )


@router.post("/simulations", response_model=SimulationRead, status_code=201)
def create_simulation(
    payload: SimulationCreate,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationRead:
    try:
        row = service.create_session(db, context.user, payload.model_dump(), request_id_value)
        return _read_with_notifications(db, row)
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.get("/simulations/{session_id}", response_model=SimulationRead)
def get_simulation(
    session_id: int,
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_session),
) -> SimulationRead:
    permissions = permission_codes(context.user)
    if "simulations:manage" not in permissions and "security:summary:read" not in permissions:
        raise AuthAPIError(403, "forbidden", "You do not have permission to view simulations.")
    owner_id = None if "simulations:manage" in permissions else context.user.id
    try:
        return _read_with_notifications(db, service.get_session(db, session_id, owner_id=owner_id))
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.get(
    "/simulations/{session_id}/alert-suggestions",
    response_model=list[SimulationAlertSuggestionRead],
)
def get_alert_suggestions(
    session_id: int,
    _: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> list[SimulationAlertSuggestionRead]:
    try:
        return [_suggestion_read(item) for item in service.alert_suggestions(db, session_id)]
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.post(
    "/simulations/{session_id}/alerts/confirm",
    response_model=SimulationAlertRead,
    status_code=201,
)
def confirm_alert_suggestion(
    session_id: int,
    payload: SimulationAlertConfirm,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationAlertRead:
    try:
        link: SimulationAlert = service.confirm_alert_suggestion(
            db, context.user, session_id, payload.alert_id, request_id_value
        )
        alert = link.alert
        return SimulationAlertRead(
            alert_id=link.alert_id,
            rule_id=alert.rule_id,
            severity=alert.severity,
            event_at=alert.event_at,
            notification_at=repository.notification_times_by_alert_ids(db, [link.alert_id]).get(link.alert_id),
            match_method=link.match_method,
            match_reason=link.match_reason,
            linked_at=link.created_at,
        )
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.post("/simulations/{session_id}/start", response_model=SimulationRead)
def start_simulation(
    session_id: int,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationRead:
    try:
        return _read_with_notifications(db, service.start_session(db, context.user, session_id, request_id_value))
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.post("/simulations/{session_id}/finish", response_model=SimulationRead)
def finish_simulation(
    session_id: int,
    payload: SimulationFinish,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationRead:
    try:
        return _read_with_notifications(
            db,
            service.finish_session(db, context.user, session_id, payload.result.model_dump(), request_id_value)
        )
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.post("/simulations/{session_id}/cancel", response_model=SimulationRead)
def cancel_simulation(
    session_id: int,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationRead:
    try:
        return _read_with_notifications(db, service.cancel_session(db, context.user, session_id, request_id_value))
    except service.SimulationError as exc:
        raise _map_error(exc) from exc


@router.post("/simulations/{session_id}/alerts", response_model=SimulationAlertRead, status_code=201)
def link_simulation_alert(
    session_id: int,
    payload: SimulationAlertLinkCreate,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("simulations:manage")),
    db: Session = Depends(get_session),
) -> SimulationAlertRead:
    try:
        link: SimulationAlert = service.link_alert(
            db, context.user, session_id, payload.alert_id, payload.match_method, payload.match_reason, request_id_value
        )
        alert = link.alert
        return SimulationAlertRead(
            alert_id=link.alert_id, rule_id=alert.rule_id, severity=alert.severity, event_at=alert.event_at,
            notification_at=repository.notification_times_by_alert_ids(db, [link.alert_id]).get(link.alert_id),
            match_method=link.match_method, match_reason=link.match_reason, linked_at=link.created_at,
        )
    except service.SimulationError as exc:
        raise _map_error(exc) from exc
