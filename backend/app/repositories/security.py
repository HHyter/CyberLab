"""Database access for security-agent observations, alerts, and incident workflows."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..models.identity import Role, User
from ..models.inventory import Asset
from ..models.security import (
    Incident,
    IncidentAlert,
    IncidentComment,
    IncidentHistory,
    Notification,
    NotificationPreference,
    SecurityAgent,
    SecurityAlert,
    SecurityCheckpoint,
    SecurityPolicy,
    SecurityQuarantine,
)


def notifications_page(session: Session, user_id: int, *, offset: int, limit: int, unread_only: bool = False):
    statement = select(Notification).where(Notification.user_id == user_id)
    count_statement = select(func.count()).select_from(Notification).where(Notification.user_id == user_id)
    if unread_only:
        statement = statement.where(Notification.read_at.is_(None))
        count_statement = count_statement.where(Notification.read_at.is_(None))
    rows = session.scalars(
        statement.order_by(Notification.created_at.desc(), Notification.id.desc()).offset(offset).limit(limit)
    ).all()
    return list(rows), int(session.scalar(count_statement) or 0)


def notification_unread_count(session: Session, user_id: int) -> int:
    return int(
        session.scalar(
            select(func.count()).select_from(Notification).where(
                Notification.user_id == user_id, Notification.read_at.is_(None)
            )
        )
        or 0
    )


def notification_by_user(session: Session, user_id: int, notification_id: int, *, for_update: bool = False):
    statement = select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
    if for_update:
        statement = statement.with_for_update()
    return session.scalar(statement)


def notification_preferences(session: Session, user_id: int) -> NotificationPreference | None:
    return session.get(NotificationPreference, user_id)


def agents_page(session: Session, *, offset: int, limit: int, status: str | None = None):
    statement = select(SecurityAgent).options(joinedload(SecurityAgent.asset)).order_by(
        SecurityAgent.name, SecurityAgent.external_id
    )
    count_statement = select(func.count()).select_from(SecurityAgent)
    if status:
        statement = statement.where(SecurityAgent.status == status)
        count_statement = count_statement.where(SecurityAgent.status == status)
    rows = session.scalars(statement.offset(offset).limit(limit)).all()
    total = int(session.scalar(count_statement) or 0)
    return list(rows), total


def agent_by_id(session: Session, agent_id: int, *, for_update: bool = False) -> SecurityAgent | None:
    statement = select(SecurityAgent).options(joinedload(SecurityAgent.asset)).where(SecurityAgent.id == agent_id)
    if for_update:
        statement = statement.with_for_update(of=SecurityAgent)
    return session.execute(statement).unique().scalar_one_or_none()


def asset_by_id(session: Session, asset_id: int) -> Asset | None:
    return session.scalar(select(Asset).where(Asset.id == asset_id))


def alerts_page(
    session: Session,
    *,
    offset: int,
    limit: int,
    status: str | None = None,
    alert_id: int | None = None,
    severity: str | None = None,
    agent_id: int | None = None,
    rule_id: str | None = None,
    from_at: datetime | None = None,
    to_at: datetime | None = None,
    source_ip: str | None = None,
):
    statement = select(SecurityAlert).order_by(SecurityAlert.event_at.desc().nullslast(), SecurityAlert.id.desc())
    count_statement = select(func.count()).select_from(SecurityAlert)
    filters = []
    if alert_id is not None:
        filters.append(SecurityAlert.id == alert_id)
    if status:
        filters.append(SecurityAlert.triage_status == status)
    if severity:
        filters.append(SecurityAlert.severity == severity)
    if agent_id is not None:
        filters.append(SecurityAlert.agent_id == agent_id)
    if rule_id:
        filters.append(SecurityAlert.rule_id == rule_id)
    if from_at is not None:
        filters.append(SecurityAlert.event_at >= from_at)
    if to_at is not None:
        filters.append(SecurityAlert.event_at <= to_at)
    if source_ip:
        filters.append(SecurityAlert.source_ip == source_ip)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    rows = session.scalars(statement.offset(offset).limit(limit)).all()
    total = int(session.scalar(count_statement) or 0)
    return list(rows), total


def alert_by_id(session: Session, alert_id: int, *, for_update: bool = False) -> SecurityAlert | None:
    statement = select(SecurityAlert).where(SecurityAlert.id == alert_id)
    if for_update:
        statement = statement.with_for_update()
    return session.scalar(statement)


def policies_page(session: Session, *, offset: int, limit: int):
    rows = session.scalars(
        select(SecurityPolicy).order_by(SecurityPolicy.name, SecurityPolicy.id).offset(offset).limit(limit)
    ).all()
    total = int(session.scalar(select(func.count()).select_from(SecurityPolicy)) or 0)
    return list(rows), total


def policy_by_id(session: Session, policy_id: int, *, for_update: bool = False) -> SecurityPolicy | None:
    statement = select(SecurityPolicy).where(SecurityPolicy.id == policy_id)
    if for_update:
        statement = statement.with_for_update()
    return session.scalar(statement)


def incidents_page(
    session: Session, *, offset: int, limit: int, status: str | None = None, incident_id: int | None = None
):
    statement = select(Incident).options(joinedload(Incident.assignee)).order_by(
        Incident.updated_at.desc(), Incident.id.desc()
    )
    count_statement = select(func.count()).select_from(Incident)
    if status:
        statement = statement.where(Incident.status == status)
        count_statement = count_statement.where(Incident.status == status)
    if incident_id is not None:
        statement = statement.where(Incident.id == incident_id)
        count_statement = count_statement.where(Incident.id == incident_id)
    rows = session.scalars(statement.offset(offset).limit(limit)).all()
    total = int(session.scalar(count_statement) or 0)
    return list(rows), total


def incident_assignees(session: Session) -> list[User]:
    return list(
        session.scalars(
            select(User)
            .join(Role, User.role_id == Role.id)
            .where(User.active.is_(True), Role.name.in_(["admin", "analyst"]))
            .order_by(User.display_name, User.id)
        ).all()
    )


def incident_by_id(session: Session, incident_id: int, *, for_update: bool = False) -> Incident | None:
    statement = select(Incident).options(joinedload(Incident.assignee)).where(Incident.id == incident_id)
    if for_update:
        statement = statement.with_for_update(of=Incident)
    return session.execute(statement).unique().scalar_one_or_none()


def incident_history(session: Session, incident_id: int) -> list[IncidentHistory]:
    return list(
        session.scalars(
            select(IncidentHistory)
            .where(IncidentHistory.incident_id == incident_id)
            .order_by(IncidentHistory.created_at, IncidentHistory.id)
        ).all()
    )


def incident_comments(session: Session, incident_id: int) -> list[IncidentComment]:
    return list(
        session.scalars(
            select(IncidentComment)
            .options(joinedload(IncidentComment.user))
            .where(IncidentComment.incident_id == incident_id)
            .order_by(IncidentComment.created_at, IncidentComment.id)
        ).all()
    )


def incident_alert_ids(session: Session, incident_id: int) -> list[int]:
    return list(
        session.scalars(
            select(IncidentAlert.alert_id)
            .where(IncidentAlert.incident_id == incident_id)
            .order_by(IncidentAlert.alert_id)
        ).all()
    )


def checkpoint_by_manager(session: Session, manager_key: str) -> SecurityCheckpoint | None:
    return session.get(SecurityCheckpoint, manager_key)


def source_counts(session: Session, manager_key: str) -> tuple[int, int, SecurityCheckpoint | None, datetime | None]:
    alert_count = int(
        session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) or 0
    )
    agent_count = int(
        session.scalar(select(func.count()).select_from(SecurityAgent).where(SecurityAgent.manager_key == manager_key)) or 0
    )
    checkpoint = checkpoint_by_manager(session, manager_key)
    last_alert_at = session.scalar(
        select(func.max(func.coalesce(SecurityAlert.event_at, SecurityAlert.ingested_at))).where(
            SecurityAlert.manager_key == manager_key
        )
    )
    return alert_count, agent_count, checkpoint, last_alert_at


def quarantine_for_range(session: Session, manager_key: str, generation: str, start: int, end: int):
    return session.scalar(
        select(SecurityQuarantine).where(
            SecurityQuarantine.manager_key == manager_key,
            SecurityQuarantine.source_generation == generation,
            SecurityQuarantine.offset_start == start,
            SecurityQuarantine.offset_end == end,
        )
    )


def notification_count(session: Session, incident_id: int) -> int:
    return int(
        session.scalar(select(func.count()).select_from(Notification).where(Notification.incident_id == incident_id)) or 0
    )
