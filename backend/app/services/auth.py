"""Authentication and session use cases."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..core.security import (
    dummy_password_check,
    hash_password,
    hash_session_token,
    session_token,
    verify_password,
)
from ..models.identity import AuthSession, User
from ..repositories.auth import (
    role_by_name,
    session_by_hash,
    user_by_username,
    write_auth_audit,
)

SESSION_LIFETIME = timedelta(hours=12)


@dataclass(frozen=True, slots=True)
class IssuedSession:
    user: User
    token: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class AuthContext:
    user: User
    session: AuthSession
    token: str


class BootstrapError(ValueError):
    """Raised when the interactive first-admin operation is not safe to run."""


def _audit(
    db: Session,
    *,
    actor_id: int | None,
    action: str,
    entity_id: str | None,
    result: str,
    request_id: str | None,
    reason: str | None = None,
) -> None:
    details: dict[str, object] = {}
    if reason:
        details["reason"] = reason
    write_auth_audit(
        db,
        actor_id=actor_id,
        action=action,
        entity_id=entity_id,
        result=result,
        details=details,
        request_id=request_id,
    )


def record_rate_limited_login(db: Session, username: str, request_id: str | None) -> None:
    _audit(
        db,
        actor_id=None,
        action="auth.login",
        entity_id=username,
        result="failure",
        request_id=request_id,
        reason="rate_limited",
    )
    db.commit()


def login(db: Session, username: str, password: str, request_id: str | None) -> IssuedSession | None:
    user = user_by_username(db, username.casefold())
    password_ok = verify_password(user.password_hash, password) if user else False
    if user is None:
        dummy_password_check(password)

    if user is None or not password_ok or not user.active:
        _audit(
            db,
            actor_id=None,
            action="auth.login",
            entity_id=username.casefold(),
            result="failure",
            request_id=request_id,
            reason="invalid_credentials",
        )
        db.commit()
        return None

    token = session_token()
    expires_at = datetime.now(UTC) + SESSION_LIFETIME
    auth_session = AuthSession(
        user_id=user.id,
        token_hash=hash_session_token(token),
        expires_at=expires_at,
    )
    db.add(auth_session)
    if PASSWORD_HASHER_NEEDS_REHASH(user.password_hash):
        user.password_hash = hash_password(password)
    db.flush()
    _audit(
        db,
        actor_id=user.id,
        action="auth.login",
        entity_id=str(user.id),
        result="success",
        request_id=request_id,
    )
    db.commit()
    return IssuedSession(user=user, token=token, expires_at=expires_at)


def PASSWORD_HASHER_NEEDS_REHASH(encoded_hash: str) -> bool:
    from ..core.security import PASSWORD_HASHER

    try:
        return PASSWORD_HASHER.check_needs_rehash(encoded_hash)
    except Exception:
        return False


def resolve_session(db: Session, token: str | None) -> AuthContext | None:
    if not token:
        return None
    auth_session = session_by_hash(db, hash_session_token(token))
    if auth_session is None or auth_session.revoked_at is not None:
        return None
    if auth_session.expires_at <= datetime.now(UTC) or not auth_session.user.active:
        return None
    return AuthContext(user=auth_session.user, session=auth_session, token=token)


def logout(db: Session, context: AuthContext, request_id: str | None) -> None:
    if context.session.revoked_at is None:
        context.session.revoked_at = datetime.now(UTC)
        _audit(
            db,
            actor_id=context.user.id,
            action="auth.logout",
            entity_id=str(context.user.id),
            result="success",
            request_id=request_id,
        )
        db.commit()


def change_password(
    db: Session,
    context: AuthContext,
    current_password: str,
    new_password: str,
    request_id: str | None,
) -> bool:
    if not verify_password(context.user.password_hash, current_password):
        _audit(
            db,
            actor_id=context.user.id,
            action="auth.password.change",
            entity_id=str(context.user.id),
            result="failure",
            request_id=request_id,
            reason="invalid_current_password",
        )
        db.commit()
        return False

    from ..repositories.auth import revoke_user_sessions

    context.user.password_hash = hash_password(new_password)
    context.user.updated_at = datetime.now(UTC)
    revoke_user_sessions(db, context.user.id)
    _audit(
        db,
        actor_id=context.user.id,
        action="auth.password.change",
        entity_id=str(context.user.id),
        result="success",
        request_id=request_id,
    )
    db.commit()
    return True


def create_first_admin(
    db: Session, username: str, display_name: str, password: str
) -> User:
    db.execute(text("SELECT pg_advisory_xact_lock(4349427561327501)"))
    existing_count = db.scalar(select(func.count()).select_from(User)) or 0
    if existing_count:
        raise BootstrapError("An account already exists; first-admin bootstrap is disabled.")
    admin_role = role_by_name(db, "admin")
    if admin_role is None:
        raise BootstrapError("Authorization seed is missing; apply database migrations first.")

    user = User(
        username=username.casefold(),
        display_name=display_name.strip(),
        password_hash=hash_password(password),
        role_id=admin_role.id,
        active=True,
    )
    db.add(user)
    db.flush()
    _audit(
        db,
        actor_id=user.id,
        action="auth.bootstrap_admin",
        entity_id=str(user.id),
        result="success",
        request_id=None,
    )
    db.commit()
    return user


def permission_codes(user: User) -> list[str]:
    return sorted(permission.code for permission in user.role.permissions)
