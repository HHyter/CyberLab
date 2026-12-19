"""Protected REST API for Wazuh source health, agents, alerts, incidents, and policies."""

from __future__ import annotations

import ipaddress
from datetime import UTC, datetime

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...integrations.wazuh import WazuhConfigurationError, WazuhManagerAPI, WazuhSettings, WazuhSourceError
from ...models.security import Incident, SecurityAgent, SecurityAlert, SecurityPolicy
from ...repositories import security as repository
from ...schemas.security import (
    AgentAssetMapping,
    AlertSeverity,
    AlertTriageRequest,
    IncidentAssigneeRead,
    IncidentAssignment,
    IncidentCommentCreate,
    IncidentCommentRead,
    IncidentCreate,
    IncidentDetailRead,
    IncidentHistoryRead,
    IncidentPage,
    IncidentRead,
    IncidentSummaryPage,
    IncidentSummaryRead,
    IncidentTransition,
    IncidentUpdate,
    PolicyCreate,
    PolicyPage,
    PolicyRead,
    PolicyUpdate,
    SecurityAgentPage,
    SecurityAgentRead,
    SecurityAlertPage,
    SecurityAlertRead,
    SecuritySourceStatusRead,
)
from ...services import security as service
from ...services.auth import permission_codes
from .dependencies import AuthAPIError, AuthContext, get_auth_context, request_id, require_csrf, require_permission

router = APIRouter(tags=["security"])
_PAGE_SIZE_MAX = 100


def _agent_read(agent: SecurityAgent) -> SecurityAgentRead:
    return SecurityAgentRead(
        id=agent.id,
        manager_key=agent.manager_key,
        external_id=agent.external_id,
        name=agent.name,
        status=agent.status,  # type: ignore[arg-type]
        asset_id=agent.asset_id,
        asset_name=agent.asset.name if agent.asset else None,
        last_seen_at=agent.last_seen_at,
        observed_at=agent.observed_at,
        manager_version=agent.manager_version,
    )


def _alert_read(alert: SecurityAlert) -> SecurityAlertRead:
    return SecurityAlertRead(
        id=alert.id,
        manager_key=alert.manager_key,
        external_id=alert.external_id,
        agent_id=alert.agent_id,
        agent_external_id=alert.agent_external_id,
        agent_name=alert.agent_name,
        rule_id=alert.rule_id,
        rule_level=alert.rule_level,
        severity=alert.severity,  # type: ignore[arg-type]
        description=alert.description,
        source_ip=str(alert.source_ip) if alert.source_ip is not None else None,
        target_ip=str(alert.target_ip) if alert.target_ip is not None else None,
        event_at=alert.event_at,
        ingested_at=alert.ingested_at,
        triage_status=alert.triage_status,  # type: ignore[arg-type]
    )


def _policy_read(policy: SecurityPolicy) -> PolicyRead:
    return PolicyRead.model_validate(policy, from_attributes=True)


def _incident_read(incident: Incident) -> IncidentRead:
    return IncidentRead(
        id=incident.id,
        title=incident.title,
        description=incident.description,
        priority=incident.priority,  # type: ignore[arg-type]
        status=incident.status,  # type: ignore[arg-type]
        assignee_id=incident.assignee_id,
        assignee_name=incident.assignee.display_name if incident.assignee else None,
        creator_id=incident.creator_id,
        auto_alert_id=incident.auto_alert_id,
        trigger_policy_id=incident.trigger_policy_id,
        resolution=incident.resolution,
        resolved_at=incident.resolved_at,
        closed_at=incident.closed_at,
        version=incident.version,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )


def _map_error(exc: service.SecurityOperationError) -> AuthAPIError:
    return AuthAPIError(exc.status_code, exc.code, exc.message)


@router.get("/api/v1/security/status", response_model=SecuritySourceStatusRead)
def get_security_status(
    _: AuthContext = Depends(require_permission("security:summary:read")),
    db: Session = Depends(get_session),
) -> SecuritySourceStatusRead:
    try:
        settings = WazuhSettings.from_env()
        config_status = settings.status
        config_error = settings.error_code
        manager_key = settings.manager_key
    except WazuhConfigurationError:
        config_status = "degraded"
        config_error = "invalid_configuration"
        manager_key = "local-manager"
    alert_count, agent_count, checkpoint, last_alert_at = repository.source_counts(db, manager_key)
    if config_status == "not_configured":
        source_status = "not_configured"
    elif checkpoint is None:
        source_status = "configured_unverified"
    else:
        source_status = checkpoint.source_status
    return SecuritySourceStatusRead(
        manager_key=manager_key,
        configuration_status=config_status,  # type: ignore[arg-type]
        source_status=source_status,  # type: ignore[arg-type]
        last_observed_at=checkpoint.updated_at if checkpoint else None,
        last_alert_at=last_alert_at,
        error_code=config_error or (checkpoint.error_code if checkpoint else None),
        gap_detected=checkpoint.gap_detected if checkpoint else False,
        initial_history_skipped=checkpoint.initial_history_skipped if checkpoint else False,
        alert_count=alert_count,
        agent_count=agent_count,
    )


@router.get("/api/v1/security/agents", response_model=SecurityAgentPage)
def list_security_agents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    status: str | None = Query(default=None, pattern="^(active|disconnected|pending|never_connected|unknown)$"),
    _: AuthContext = Depends(require_permission("security:summary:read")),
    db: Session = Depends(get_session),
) -> SecurityAgentPage:
    rows, total = repository.agents_page(db, offset=(page - 1) * page_size, limit=page_size, status=status)
    return SecurityAgentPage(items=[_agent_read(item) for item in rows], total=total, page=page, page_size=page_size)


@router.post(
    "/api/v1/security/agents/sync",
    response_model=SecurityAgentPage,
    dependencies=[Depends(require_csrf), Depends(require_permission("agents:manage"))],
)
def sync_security_agents(
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("agents:manage")),
    db: Session = Depends(get_session),
) -> SecurityAgentPage:
    try:
        settings = WazuhSettings.from_env()
        if settings.status != "configured_unverified":
            raise WazuhConfigurationError("Wazuh source configuration is incomplete.")
        observations = WazuhManagerAPI(settings).list_agents()
        service.sync_agents(db, settings.manager_key, observations, actor=context.user, request_id=request_id_value)
    except WazuhConfigurationError as exc:
        raise AuthAPIError(503, "source_not_configured", "Wazuh Manager API is not configured for verified TLS access.") from exc
    except WazuhSourceError as exc:
        raise AuthAPIError(503, "source_unavailable", "Wazuh Manager API could not be verified.") from exc
    rows, total = repository.agents_page(db, offset=0, limit=_PAGE_SIZE_MAX)
    return SecurityAgentPage(items=[_agent_read(item) for item in rows], total=total, page=1, page_size=_PAGE_SIZE_MAX)


@router.patch(
    "/api/v1/security/agents/{agent_id}/asset",
    response_model=SecurityAgentRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("agents:manage"))],
)
def map_security_agent(
    agent_id: int,
    payload: AgentAssetMapping,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("agents:manage")),
    db: Session = Depends(get_session),
) -> SecurityAgentRead:
    try:
        return _agent_read(service.map_agent_asset(db, context.user, agent_id, payload.asset_id, request_id_value))
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.get("/api/v1/security/alerts", response_model=SecurityAlertPage)
def list_security_alerts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    alert_id: int | None = Query(default=None, ge=1, le=2_147_483_647),
    triage_status: str | None = Query(default=None, pattern="^(open|acknowledged|false_positive)$"),
    legacy_status: str | None = Query(default=None, alias="status", pattern="^(open|acknowledged|false_positive)$", include_in_schema=False),
    severity: AlertSeverity | None = Query(default=None),
    agent_id: int | None = Query(default=None, ge=1, le=2_147_483_647),
    rule_id: str | None = Query(default=None, min_length=1, max_length=80),
    from_at: datetime | None = Query(default=None, alias="from"),
    to_at: datetime | None = Query(default=None, alias="to"),
    source_ip: str | None = Query(default=None, min_length=1, max_length=45),
    _: AuthContext = Depends(require_permission("security:raw:read")),
    db: Session = Depends(get_session),
) -> SecurityAlertPage:
    if triage_status and legacy_status and triage_status != legacy_status:
        raise AuthAPIError(422, "invalid_filter", "Use one matching triage status filter.")
    if (from_at is not None and (from_at.tzinfo is None or from_at.utcoffset() is None)) or (
        to_at is not None and (to_at.tzinfo is None or to_at.utcoffset() is None)
    ):
        raise AuthAPIError(422, "invalid_time_filter", "Alert time filters must include a UTC offset.")
    from_utc = from_at.astimezone(UTC) if from_at is not None else None
    to_utc = to_at.astimezone(UTC) if to_at is not None else None
    if from_utc is not None and to_utc is not None and from_utc > to_utc:
        raise AuthAPIError(422, "invalid_time_range", "The start time must not be later than the end time.")
    normalized_rule_id = rule_id.strip() if rule_id is not None else None
    if normalized_rule_id == "":
        raise AuthAPIError(422, "invalid_rule_id", "The rule ID filter cannot be blank.")
    normalized_source_ip = None
    if source_ip is not None:
        try:
            normalized_source_ip = str(ipaddress.ip_address(source_ip))
        except ValueError as exc:
            raise AuthAPIError(422, "invalid_source_ip", "The source IP filter must be a valid IPv4 or IPv6 address.") from exc
    rows, total = repository.alerts_page(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        status=triage_status or legacy_status,
        alert_id=alert_id,
        severity=severity,
        agent_id=agent_id,
        rule_id=normalized_rule_id,
        from_at=from_utc,
        to_at=to_utc,
        source_ip=normalized_source_ip,
    )
    return SecurityAlertPage(items=[_alert_read(item) for item in rows], total=total, page=page, page_size=page_size)


@router.get("/api/v1/security/alerts/{alert_id}", response_model=SecurityAlertRead)
def get_security_alert(
    alert_id: int,
    _: AuthContext = Depends(require_permission("security:raw:read")),
    db: Session = Depends(get_session),
) -> SecurityAlertRead:
    alert = repository.alert_by_id(db, alert_id)
    if alert is None:
        raise AuthAPIError(404, "not_found", "The security alert was not found.")
    return _alert_read(alert)


@router.post(
    "/api/v1/security/alerts/{alert_id}/triage",
    response_model=SecurityAlertRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("alerts:triage"))],
)
def triage_security_alert(
    alert_id: int,
    payload: AlertTriageRequest,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("alerts:triage")),
    db: Session = Depends(get_session),
) -> SecurityAlertRead:
    try:
        return _alert_read(service.triage_alert(db, context.user, alert_id, payload.status, payload.reason, request_id_value))
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.get("/api/v1/incidents", response_model=IncidentPage | IncidentSummaryPage)
def list_incidents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    status: str | None = Query(default=None, pattern="^(open|investigating|resolved|closed)$"),
    incident_id: int | None = Query(default=None, ge=1, le=2_147_483_647),
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_session),
) -> IncidentPage | IncidentSummaryPage:
    permissions = permission_codes(context.user)
    can_manage = "incidents:manage" in permissions
    if not can_manage and "security:summary:read" not in permissions:
        raise AuthAPIError(403, "forbidden", "You do not have permission to view incident summaries.")
    rows, total = repository.incidents_page(
        db, offset=(page - 1) * page_size, limit=page_size, status=status, incident_id=incident_id
    )
    if can_manage:
        return IncidentPage(items=[_incident_read(item) for item in rows], total=total, page=page, page_size=page_size)
    return IncidentSummaryPage(
        items=[
            IncidentSummaryRead(
                id=item.id,
                title=item.title,
                priority=item.priority,
                status=item.status,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/api/v1/incidents/assignees", response_model=list[IncidentAssigneeRead])
def list_incident_assignees(
    _: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> list[IncidentAssigneeRead]:
    return [
        IncidentAssigneeRead(id=user.id, username=user.username, display_name=user.display_name, role=user.role.name)
        for user in repository.incident_assignees(db)
    ]


@router.post(
    "/api/v1/incidents",
    response_model=IncidentRead,
    status_code=201,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def create_incident(
    payload: IncidentCreate,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentRead:
    try:
        result = service.create_incident(db, context.user, payload.model_dump(), request_id_value)
        return _incident_read(result)
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.get("/api/v1/incidents/{incident_id}", response_model=IncidentDetailRead)
def get_incident(
    incident_id: int,
    _: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentDetailRead:
    incident = repository.incident_by_id(db, incident_id)
    if incident is None:
        raise AuthAPIError(404, "not_found", "The incident was not found.")
    return IncidentDetailRead(
        **_incident_read(incident).model_dump(),
        history=[IncidentHistoryRead.model_validate(item, from_attributes=True) for item in repository.incident_history(db, incident_id)],
        comments=[
            IncidentCommentRead(
                id=item.id,
                user_id=item.user_id,
                username=item.user.username,
                body=item.body,
                created_at=item.created_at,
            )
            for item in repository.incident_comments(db, incident_id)
        ],
        alert_ids=sorted(set(repository.incident_alert_ids(db, incident_id)) | ({incident.auto_alert_id} if incident.auto_alert_id else set())),
    )


@router.patch(
    "/api/v1/incidents/{incident_id}",
    response_model=IncidentRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentRead:
    try:
        result = service.update_incident(db, context.user, incident_id, payload.model_dump(exclude_unset=True), request_id_value)
        return _incident_read(result)
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.patch(
    "/api/v1/incidents/{incident_id}/assignment",
    response_model=IncidentRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def assign_incident(
    incident_id: int,
    payload: IncidentAssignment,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentRead:
    try:
        return _incident_read(service.assign_incident(db, context.user, incident_id, payload.assignee_id, request_id_value))
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.post(
    "/api/v1/incidents/{incident_id}/comments",
    response_model=IncidentCommentRead,
    status_code=201,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def comment_incident(
    incident_id: int,
    payload: IncidentCommentCreate,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentCommentRead:
    try:
        result = service.add_incident_comment(db, context.user, incident_id, payload.body, request_id_value)
        return IncidentCommentRead(id=result.id, user_id=result.user_id, username=context.user.username, body=result.body, created_at=result.created_at)
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.post(
    "/api/v1/incidents/{incident_id}/alerts",
    status_code=204,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def link_incident_alert(
    incident_id: int,
    alert_id: int = Body(embed=True, ge=1),
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.link_alert(db, context.user, incident_id, alert_id, request_id_value)
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.post(
    "/api/v1/incidents/{incident_id}/transition",
    response_model=IncidentRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("incidents:manage"))],
)
def transition_incident(
    incident_id: int,
    payload: IncidentTransition,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("incidents:manage")),
    db: Session = Depends(get_session),
) -> IncidentRead:
    try:
        result = service.transition_incident(
            db, context.user, incident_id, payload.to_status, payload.resolution, payload.reason, request_id_value
        )
        return _incident_read(result)
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.get("/api/v1/policies", response_model=PolicyPage)
def list_policies(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    _: AuthContext = Depends(require_permission("policies:manage")),
    db: Session = Depends(get_session),
) -> PolicyPage:
    rows, total = repository.policies_page(db, offset=(page - 1) * page_size, limit=page_size)
    return PolicyPage(items=[_policy_read(item) for item in rows], total=total, page=page, page_size=page_size)


@router.post(
    "/api/v1/policies",
    response_model=PolicyRead,
    status_code=201,
    dependencies=[Depends(require_csrf), Depends(require_permission("policies:manage"))],
)
def create_policy(
    payload: PolicyCreate,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("policies:manage")),
    db: Session = Depends(get_session),
) -> PolicyRead:
    try:
        return _policy_read(service.create_policy(db, context.user, payload.model_dump(), request_id_value))
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc


@router.patch(
    "/api/v1/policies/{policy_id}",
    response_model=PolicyRead,
    dependencies=[Depends(require_csrf), Depends(require_permission("policies:manage"))],
)
def update_policy(
    policy_id: int,
    payload: PolicyUpdate,
    request_id_value: str | None = Depends(request_id),
    context: AuthContext = Depends(require_permission("policies:manage")),
    db: Session = Depends(get_session),
) -> PolicyRead:
    try:
        return _policy_read(service.update_policy(db, context.user, policy_id, payload.model_dump(exclude_unset=True), request_id_value))
    except service.SecurityOperationError as exc:
        raise _map_error(exc) from exc
