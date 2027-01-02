"""Repositories for identity, sessions, and authentication audit records."""

from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session, joinedload

from ..models.identity import AuditLog, AuthSession, Role, User


def user_by_username(session: Session, username: str) -> User | None:
    statement = (
        select(User)
        .options(joinedload(User.role).selectinload(Role.permissions))
        .where(User.username == username)
    )
    return session.execute(statement).unique().scalar_one_or_none()


def user_by_id(session: Session, user_id: int) -> User | None:
    statement = (
        select(User)
        .options(joinedload(User.role).selectinload(Role.permissions))
        .where(User.id == user_id)
    )
    return session.execute(statement).unique().scalar_one_or_none()


def session_by_hash(session: Session, token_hash: str) -> AuthSession | None:
    statement = (
        select(AuthSession)
        .options(
            joinedload(AuthSession.user)
            .joinedload(User.role)
            .selectinload(Role.permissions)
        )
        .where(AuthSession.token_hash == token_hash)
    )
    return session.execute(statement).unique().scalar_one_or_none()


def revoke_user_sessions(
    session: Session, user_id: int, *, except_session_id: int | None = None
) -> int:
    statement = update(AuthSession).where(
        AuthSession.user_id == user_id,
        AuthSession.revoked_at.is_(None),
    )
    if except_session_id is not None:
        statement = statement.where(AuthSession.id != except_session_id)
    result = cast(CursorResult[Any], session.execute(statement.values(revoked_at=datetime.now(UTC))))
    return int(result.rowcount or 0)


def write_auth_audit(
    session: Session,
    *,
    actor_id: int | None,
    action: str,
    entity_id: str | None,
    result: str,
    details: dict[str, object],
    request_id: str | None,
    entity_type: str | None = None,
) -> None:
    session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type=entity_type or ("user" if entity_id is not None else "authentication"),
            entity_id=entity_id,
            result=result,
            details_json=details,
            request_id=request_id,
        )
    )


def role_by_name(session: Session, name: str) -> Role | None:
    return session.scalar(select(Role).where(Role.name == name))


def role_by_id(session: Session, role_id: int) -> Role | None:
    return session.scalar(select(Role).where(Role.id == role_id))


def list_roles(session: Session) -> list[Role]:
    return list(session.scalars(select(Role).order_by(Role.id)).all())


def list_permissions(session: Session):
    from ..models.identity import Permission

    return list(session.scalars(select(Permission).order_by(Permission.code)).all())


def list_users(session: Session, *, offset: int, limit: int) -> tuple[list[User], int]:
    rows = session.scalars(
        select(User)
        .options(joinedload(User.role))
        .order_by(User.username)
        .offset(offset)
        .limit(limit)
    ).all()
    total = int(session.scalar(select(func.count()).select_from(User)) or 0)
    return list(rows), total


def audit_logs(
    session: Session,
    *,
    offset: int,
    limit: int,
    actor_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    result: str | None = None,
    from_at: datetime | None = None,
    to_at: datetime | None = None,
) -> tuple[list[AuditLog], int]:
    from sqlalchemy import desc

    filters = []
    if actor_id is not None:
        filters.append(AuditLog.actor_id == actor_id)
    if action:
        filters.append(AuditLog.action == action)
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    if entity_id:
        filters.append(AuditLog.entity_id == entity_id)
    if result:
        filters.append(AuditLog.result == result)
    if from_at is not None:
        filters.append(AuditLog.created_at >= from_at)
    if to_at is not None:
        filters.append(AuditLog.created_at <= to_at)
    rows = session.scalars(
        select(AuditLog).where(*filters).order_by(desc(AuditLog.created_at), desc(AuditLog.id)).offset(offset).limit(limit)
    ).all()
    total = int(session.scalar(select(func.count()).select_from(AuditLog).where(*filters)) or 0)
    return list(rows), total


def active_admin_count(session: Session) -> int:
    statement = select(func.count()).select_from(User).join(Role).where(
        User.active.is_(True), Role.name == "admin"
    )
    return int(session.scalar(statement) or 0)
