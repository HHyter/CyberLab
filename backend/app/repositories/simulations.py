"""Database access for manual simulation catalog and session metadata."""

from datetime import datetime

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models.inventory import Asset, VirtualMachine, VirtualMachineAsset
from ..models.security import (
    AttackScenario,
    Notification,
    SecurityAgent,
    SecurityAlert,
    SimulationAlert,
    SimulationResult,
    SimulationSession,
)


def scenarios(session: Session, *, include_disabled: bool) -> list[AttackScenario]:
    statement = select(AttackScenario).order_by(AttackScenario.title, AttackScenario.id)
    if not include_disabled:
        statement = statement.where(AttackScenario.enabled.is_(True))
    return list(session.scalars(statement).all())


def scenario_by_id(session: Session, scenario_id: int, *, lock: bool = False) -> AttackScenario | None:
    statement = select(AttackScenario).where(AttackScenario.id == scenario_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def vm_by_id(session: Session, vm_id: int) -> VirtualMachine | None:
    return session.scalar(select(VirtualMachine).where(VirtualMachine.id == vm_id))


def sessions_page(session: Session, *, offset: int, limit: int, user_id: int | None):
    statement = (
        select(SimulationSession)
        .options(
            joinedload(SimulationSession.scenario),
            joinedload(SimulationSession.source_vm),
            joinedload(SimulationSession.target_vm),
            selectinload(SimulationSession.alerts).joinedload(SimulationAlert.alert),
            selectinload(SimulationSession.result),
        )
        .order_by(SimulationSession.created_at.desc(), SimulationSession.id.desc())
    )
    count = select(func.count()).select_from(SimulationSession)
    if user_id is not None:
        statement = statement.where(SimulationSession.user_id == user_id)
        count = count.where(SimulationSession.user_id == user_id)
    rows = session.execute(statement.offset(offset).limit(limit)).unique().scalars().all()
    return list(rows), int(session.scalar(count) or 0)


def session_by_id(session: Session, session_id: int, *, lock: bool = False) -> SimulationSession | None:
    statement = (
        select(SimulationSession)
        .options(
            joinedload(SimulationSession.scenario),
            joinedload(SimulationSession.source_vm),
            joinedload(SimulationSession.target_vm),
            selectinload(SimulationSession.alerts).joinedload(SimulationAlert.alert),
            selectinload(SimulationSession.result),
        )
        .where(SimulationSession.id == session_id)
    )
    if lock:
        statement = statement.with_for_update(of=SimulationSession)
    return session.execute(statement).unique().scalar_one_or_none()


def alert_by_id(session: Session, alert_id: int) -> SecurityAlert | None:
    return session.scalar(select(SecurityAlert).where(SecurityAlert.id == alert_id))


def alert_link(session: Session, session_id: int, alert_id: int) -> SimulationAlert | None:
    return session.get(SimulationAlert, (session_id, alert_id))


def first_notification_at(session: Session, alert_id: int) -> datetime | None:
    statement = (
        select(Notification.created_at)
        .where(Notification.alert_id == alert_id)
        .order_by(Notification.created_at.asc(), Notification.id.asc())
        .limit(1)
    )
    return session.scalar(statement)


def notification_times_by_alert_ids(session: Session, alert_ids: list[int]) -> dict[int, datetime]:
    """Return the first persisted notification timestamp for each requested alert."""
    unique_ids = sorted(set(alert_ids))
    if not unique_ids:
        return {}
    statement = (
        select(Notification.alert_id, func.min(Notification.created_at))
        .where(Notification.alert_id.in_(unique_ids))
        .group_by(Notification.alert_id)
    )
    return {
        int(alert_id): created_at
        for alert_id, created_at in session.execute(statement)
        if alert_id is not None and created_at is not None
    }


def alert_candidates(session: Session, simulation: SimulationSession, *, now: datetime) -> list[tuple[SecurityAlert, bool, bool]]:
    """Return bounded alerts whose time and explicit asset identity match a session.

    A candidate must either come from a Wazuh agent explicitly linked to the
    target VM's asset, or match both linked source and target asset IPs. The
    query never links evidence; a privileged human must confirm it separately.
    """
    if simulation.started_at is None:
        return []

    source_asset_id = (
        select(VirtualMachineAsset.asset_id)
        .where(VirtualMachineAsset.vm_id == simulation.source_vm_id)
        .scalar_subquery()
    )
    target_asset_id = (
        select(VirtualMachineAsset.asset_id)
        .where(VirtualMachineAsset.vm_id == simulation.target_vm_id)
        .scalar_subquery()
    )
    source_asset_ip = select(Asset.ip_address).where(Asset.id == source_asset_id).scalar_subquery()
    target_asset_ip = select(Asset.ip_address).where(Asset.id == target_asset_id).scalar_subquery()

    target_agent_match = exists(
        select(1).where(
            SecurityAgent.id == SecurityAlert.agent_id,
            SecurityAgent.asset_id == target_asset_id,
        )
    )
    endpoint_pair_match = and_(
        source_asset_ip.is_not(None),
        target_asset_ip.is_not(None),
        SecurityAlert.source_ip == source_asset_ip,
        SecurityAlert.target_ip == target_asset_ip,
    )
    already_linked = exists(
        select(1).where(
            SimulationAlert.session_id == simulation.id,
            SimulationAlert.alert_id == SecurityAlert.id,
        )
    )
    event_end = simulation.ended_at or now
    statement = (
        select(SecurityAlert, target_agent_match, endpoint_pair_match)
        .where(
            SecurityAlert.event_at.is_not(None),
            SecurityAlert.event_at >= simulation.started_at,
            SecurityAlert.event_at <= event_end,
            or_(target_agent_match, endpoint_pair_match),
            ~already_linked,
        )
        .order_by(SecurityAlert.event_at.desc(), SecurityAlert.id.desc())
        .limit(50)
    )
    return [(alert, bool(target_match), bool(ip_match)) for alert, target_match, ip_match in session.execute(statement)]


def result_by_session(session: Session, session_id: int) -> SimulationResult | None:
    return session.get(SimulationResult, session_id)
