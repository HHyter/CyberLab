"""Authentication, authorization, Origin, and CSRF dependencies."""

from uuid import uuid4

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from ...core.config import ALLOWED_ORIGINS
from ...core.security import csrf_matches
from ...database.engine import get_session
from ...models.identity import User
from ...services.auth import AuthContext, permission_codes, resolve_session

SESSION_COOKIE = "cyberlab_session"
CSRF_HEADER = "X-CSRF-Token"


class AuthAPIError(Exception):
    def __init__(self, status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers or {}


def request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid4()))


def require_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if not origin or origin not in ALLOWED_ORIGINS:
        raise AuthAPIError(403, "origin_forbidden", "Request origin is not allowed.")


def get_auth_context(
    request: Request,
    db: Session = Depends(get_session),
) -> AuthContext:
    context = resolve_session(db, request.cookies.get(SESSION_COOKIE))
    if context is None:
        raise AuthAPIError(401, "unauthorized", "Authentication is required.")
    return context


def get_current_user(context: AuthContext = Depends(get_auth_context)) -> User:
    return context.user


def require_permission(code: str):
    def dependency(context: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if code not in permission_codes(context.user):
            raise AuthAPIError(403, "forbidden", "You do not have permission to perform this action.")
        return context

    return dependency


def require_csrf(
    request: Request,
    context: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    require_origin(request)
    supplied = request.headers.get(CSRF_HEADER, "")
    if not supplied or not csrf_matches(context.token, supplied):
        raise AuthAPIError(403, "csrf_failed", "The request could not be verified.")
    return context
