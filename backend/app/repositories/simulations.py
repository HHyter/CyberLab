"""Database access for manual simulation catalog and session metadata."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models.inventory import VirtualMachine
from ..models.security import (
    AttackScenario,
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


def result_by_session(session: Session, session_id: int) -> SimulationResult | None:
    return session.get(SimulationResult, session_id)
