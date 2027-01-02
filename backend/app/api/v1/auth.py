"""Login, profile, user management, roles, and audit REST endpoints."""

import os
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...core.rate_limit import LoginRateLimiter
from ...core.security import csrf_token
from ...database.engine import get_session
from ...models.identity import AuditLog, User
from ...repositories import security as security_repository
from ...repositories.auth import audit_logs, list_permissions, list_roles
from ...schemas.auth import (
    AuditLogPage,
    AuditLogRead,
    AuthMeResponse,
    ChangePasswordRequest,
    DashboardIncidents,
    DashboardSummary,
    LoginRequest,
    LoginResponse,
    PermissionPage,
    PermissionRead,
    RolePage,
    RoleRead,
    RoleUpdateRequest,
    UserCreateRequest,
    UserListItem,
    UserPage,
    UserPasswordResetRequest,
    UserPublic,
    UserUpdateRequest,
)
from ...services import auth as auth_service
from ...services import users as user_service
from ...services.security_source import security_source_snapshot
from .dependencies import (
    SESSION_COOKIE,
    AuthAPIError,
    AuthContext,
    get_auth_context,
    permission_codes,
    request_id,
    require_csrf,
    require_origin,
    require_permission,
)

router = APIRouter(prefix="/api/v1")
login_limiter = LoginRateLimiter()
_PAGE_SIZE_MAX = 100


def _user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role.name,
    )


def _user_item(user: User) -> UserListItem:
    return UserListItem(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        active=user.active,
        role_id=user.role_id,
        role=user.role.name,
        created_at=user.created_at.isoformat(),
        updated_at=user.updated_at.isoformat(),
    )


def _require_admin(context: AuthContext = Depends(require_permission("users:manage"))) -> AuthContext:
    return context


def _handle_user_error(error: Exception) -> None:
    if isinstance(error, user_service.UserNotFoundError):
        raise AuthAPIError(404, "not_found", "User was not found.") from error
    if isinstance(error, user_service.RoleNotFoundError):
        raise AuthAPIError(422, "invalid_role", str(error)) from error
    if isinstance(error, user_service.UserConflictError):
        raise AuthAPIError(409, "conflict", str(error)) from error
    raise error


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_session)):
    require_origin(request)
    normalized_username = payload.username.casefold()
    remote = request.client.host if request.client else "unknown"
    ip_key = f"{remote}:ip"
    account_key = f"{remote}:account:{normalized_username}"
    ip_allowed, ip_retry = login_limiter.allow(ip_key)
    account_allowed, account_retry = login_limiter.allow(account_key)
    req_id = request_id(request)
    if not ip_allowed or not account_allowed:
        try:
            auth_service.record_rate_limited_login(db, normalized_username, req_id)
        except SQLAlchemyError as exc:
            db.rollback()
            raise AuthAPIError(503, "database_unavailable", "Authentication storage is unavailable.") from exc
        raise AuthAPIError(
            429,
            "rate_limited",
            "Too many login attempts. Try again later.",
            headers={"Retry-After": str(max(ip_retry, account_retry))},
        )

    try:
        issued = auth_service.login(db, normalized_username, payload.password, req_id)
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "Authentication storage is unavailable.") from exc
    if issued is None:
        raise AuthAPIError(401, "invalid_credentials", "Username or password is incorrect.")

    login_limiter.clear(ip_key)
    login_limiter.clear(account_key)
    secure_cookie = request.url.scheme == "https" or os.getenv("CYBERLAB_COOKIE_SECURE", "").casefold() == "true"
    response.set_cookie(
        key=SESSION_COOKIE,
        value=issued.token,
        max_age=int(auth_service.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=secure_cookie,
        samesite="strict",
        path="/",
    )
    user = _user_public(issued.user)
    return LoginResponse(user=user, csrf_token=csrf_token(issued.token))


@router.post("/auth/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> Response:
    try:
        auth_service.logout(db, context, request_id(request))
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "Authentication storage is unavailable.") from exc
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="strict")
    response.status_code = 204
    return response


@router.get("/auth/me", response_model=AuthMeResponse)
def me(context: AuthContext = Depends(get_auth_context)) -> AuthMeResponse:
    return AuthMeResponse(
        user=_user_public(context.user),
        csrf_token=csrf_token(context.token),
        permissions=permission_codes(context.user),
    )


@router.post("/auth/password", status_code=204)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> Response:
    try:
        changed = auth_service.change_password(
            db,
            context,
            payload.current_password,
            payload.new_password,
            request_id(request),
        )
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "Authentication storage is unavailable.") from exc
    if not changed:
        raise AuthAPIError(400, "password_rejected", "Current password is incorrect.")
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="strict")
    response.status_code = 204
    return response


@router.get("/users", response_model=UserPage)
def users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    context: AuthContext = Depends(_require_admin),
    db: Session = Depends(get_session),
):
    rows, total = user_service.get_users(db, page=page, page_size=page_size)
    return {"items": [_user_item(row) for row in rows], "total": total, "page": page, "page_size": page_size}


@router.post("/users", status_code=201, response_model=UserListItem)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    _: AuthContext = Depends(_require_admin),
    db: Session = Depends(get_session),
):
    require_origin(request)
    try:
        user = user_service.create_user(db, context.user, payload, request_id(request))
    except (user_service.UserNotFoundError, user_service.RoleNotFoundError, user_service.UserConflictError) as exc:
        _handle_user_error(exc)
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "User storage is unavailable.") from exc
    return _user_item(user)


@router.patch("/users/{user_id}", response_model=UserListItem)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    _: AuthContext = Depends(_require_admin),
    db: Session = Depends(get_session),
):
    try:
        user = user_service.update_user(db, context.user, user_id, payload, request_id(request))
    except (user_service.UserNotFoundError, user_service.RoleNotFoundError, user_service.UserConflictError) as exc:
        _handle_user_error(exc)
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "User storage is unavailable.") from exc
    return _user_item(user)


@router.post("/users/{user_id}/reset-password", status_code=204)
def reset_user_password(
    user_id: int,
    payload: UserPasswordResetRequest,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    _: AuthContext = Depends(_require_admin),
    db: Session = Depends(get_session),
) -> Response:
    require_origin(request)
    try:
        user_service.reset_user_password(db, context.user, user_id, payload.new_password, request_id(request))
    except user_service.UserNotFoundError as exc:
        raise AuthAPIError(404, "not_found", "User was not found.") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "User storage is unavailable.") from exc
    return Response(status_code=204)


@router.delete("/users/{user_id}", status_code=204)
def disable_user(
    user_id: int,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    _: AuthContext = Depends(_require_admin),
    db: Session = Depends(get_session),
) -> Response:
    try:
        user_service.disable_user(db, context.user, user_id, request_id(request))
    except (user_service.UserNotFoundError, user_service.RoleNotFoundError, user_service.UserConflictError) as exc:
        _handle_user_error(exc)
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "User storage is unavailable.") from exc
    return Response(status_code=204)


@router.get("/roles", response_model=RolePage)
def roles(context: AuthContext = Depends(require_permission("roles:read")), db: Session = Depends(get_session)):
    items = [
        RoleRead(id=role.id, name=role.name, permissions=sorted(permission.code for permission in role.permissions))
        for role in list_roles(db)
    ]
    return {"items": items, "total": len(items)}


@router.get("/permissions", response_model=PermissionPage)
def permissions(
    context: AuthContext = Depends(require_permission("roles:read")), db: Session = Depends(get_session)
):
    items = list_permissions(db)
    return {
        "items": [PermissionRead(id=item.id, code=item.code) for item in items],
        "total": len(items),
    }


@router.patch("/roles/{role_id}")
def update_role(
    role_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    context: AuthContext = Depends(require_csrf),
    _: AuthContext = Depends(require_permission("roles:manage")),
    db: Session = Depends(get_session),
):
    try:
        role = user_service.update_role_permissions(
            db, context.user, role_id, payload.permission_codes, request_id(request)
        )
    except user_service.RoleNotFoundError as exc:
        raise AuthAPIError(404, "not_found", "Role was not found.") from exc
    except user_service.RolePermissionError as exc:
        raise AuthAPIError(422, "invalid_permissions", str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "database_unavailable", "Role storage is unavailable.") from exc
    return RoleRead(
        id=role.id,
        name=role.name,
        permissions=sorted(permission.code for permission in role.permissions),
    )


@router.get("/audit-logs", response_model=AuditLogPage)
def get_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    actor_id: int | None = Query(default=None, ge=1, le=2_147_483_647),
    action: str | None = Query(default=None, min_length=1, max_length=100),
    entity_type: str | None = Query(default=None, min_length=1, max_length=80),
    entity_id: str | None = Query(default=None, min_length=1, max_length=128),
    result: Literal["success", "failure", "partial", "accepted", "unchanged", "failed", "uncertain"] | None = None,
    from_at: datetime | None = Query(default=None, alias="from"),
    to_at: datetime | None = Query(default=None, alias="to"),
    context: AuthContext = Depends(require_permission("audit:read")),
    db: Session = Depends(get_session),
):
    if (from_at is not None and (from_at.tzinfo is None or from_at.utcoffset() is None)) or (
        to_at is not None and (to_at.tzinfo is None or to_at.utcoffset() is None)
    ):
        raise AuthAPIError(422, "invalid_time_filter", "Audit time filters must include a UTC offset.")
    from_utc = from_at.astimezone(UTC) if from_at is not None else None
    to_utc = to_at.astimezone(UTC) if to_at is not None else None
    if from_utc is not None and to_utc is not None and from_utc > to_utc:
        raise AuthAPIError(422, "invalid_time_range", "The start time must not be later than the end time.")
    rows, total = audit_logs(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        result=result,
        from_at=from_utc,
        to_at=to_utc,
    )
    return {
        "items": [
            AuditLogRead(
                id=row.id,
                actor_id=row.actor_id,
                actor_username=row.actor.username if row.actor else None,
                action=row.action,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                result=row.result,
                details_json=row.details_json,
                request_id=row.request_id,
                created_at=row.created_at.isoformat(),
            )
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/dashboard", response_model=DashboardSummary)
def dashboard(context: AuthContext = Depends(require_permission("inventory:read")), db: Session = Depends(get_session)):
    from ...repositories.auth import audit_logs
    from ...repositories.inventory import (
        dashboard_asset_counts,
        dashboard_job_counts,
        dashboard_vm_counts,
        list_hypervisors,
        list_jobs,
    )
    from ...services.monitoring import windows_host_metrics

    vm_counts = dashboard_vm_counts(db)
    asset_counts = dashboard_asset_counts(db)
    job_counts = dashboard_job_counts(db)
    job_rows, _ = list_jobs(db, offset=0, limit=5, status=None)
    provider_rows = list_hypervisors(db)
    can_read_security_summary = "security:summary:read" in permission_codes(context.user)
    security_summary = security_repository.dashboard_security_summary(db) if can_read_security_summary else None
    source_snapshot = security_source_snapshot(db) if can_read_security_summary else None
    activity_rows: list[AuditLog] = []
    if "audit:read" in permission_codes(context.user):
        activity_rows, _ = audit_logs(db, offset=0, limit=5)
    metrics = windows_host_metrics()
    return {
        "source": "PostgreSQL",
        "vms": vm_counts,
        "assets": asset_counts,
        "hypervisors": [
            {
                "provider": item.kind,
                "available": item.available,
                "last_checked_at": item.last_checked_at,
                "last_error_code": item.last_error_code,
            }
            for item in provider_rows
        ],
        "jobs_failed": job_counts["failed"],
        "jobs_uncertain": job_counts["uncertain"],
        "recent_jobs": [
            {
                "id": str(job.id),
                "vm_id": job.vm_id,
                "vm_name": job.vm.display_name or job.vm.name,
                "provider": job.vm.hypervisor.kind,
                "action": job.action,
                "status": job.status,
                "state_before": job.state_before,
                "state_after": job.state_after,
                "error_code": job.error_code,
                "created_at": job.created_at,
            }
            for job in job_rows
        ],
        "recent_activity": [
            {
                "id": row.id,
                "actor_username": row.actor.username if row.actor else None,
                "action": row.action,
                "entity_type": row.entity_type,
                "result": row.result,
                "created_at": row.created_at,
            }
            for row in activity_rows
        ],
        "alerts_open": security_summary["open"] if security_summary is not None else None,
        "alerts_total": security_summary["total"] if security_summary is not None else None,
        "alerts": (
            {
                "visible": True,
                "open": security_summary["open"],
                "total": security_summary["total"],
                "source_status": source_snapshot.source_status,
                "last_received_at": security_summary["last_received_at"],
                "by_category": security_summary["by_category"],
                "by_severity": security_summary["by_severity"],
                "by_day": security_summary["by_day"],
            }
            if security_summary is not None and source_snapshot is not None
            else {
                "visible": False,
                "open": None,
                "total": None,
                "source_status": "restricted",
                "last_received_at": None,
                "by_category": None,
                "by_severity": None,
                "by_day": [],
            }
        ),
        "incidents": (
            DashboardIncidents(
                total=(
                    security_summary["incidents"]["open"]
                    + security_summary["incidents"]["investigating"]
                    + security_summary["incidents"]["resolved"]
                    + security_summary["incidents"]["closed"]
                ),
                open=security_summary["incidents"]["open"] + security_summary["incidents"]["investigating"],
                investigating=security_summary["incidents"]["investigating"],
                resolved=security_summary["incidents"]["resolved"],
                closed=security_summary["incidents"]["closed"],
            )
            if security_summary is not None
            else None
        ),
        "resources": metrics,
    }
