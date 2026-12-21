"""User and role management use cases with audit and session revocation."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.security import hash_password
from ..models.identity import Role, User
from ..repositories.auth import (
    active_admin_count,
    list_permissions,
    list_roles,
    list_users,
    revoke_user_sessions,
    role_by_id,
    user_by_id,
    user_by_username,
    write_auth_audit,
)
from ..schemas.auth import UserCreateRequest, UserUpdateRequest


class UserNotFoundError(LookupError):
    pass


class UserConflictError(ValueError):
    pass


class RoleNotFoundError(ValueError):
    pass


class RolePermissionError(ValueError):
    pass


def get_users(db: Session, *, page: int, page_size: int) -> tuple[list[User], int]:
    return list_users(db, offset=(page - 1) * page_size, limit=page_size)


def get_roles(db: Session) -> list[Role]:
    return list_roles(db)


def get_permissions(db: Session):
    return list_permissions(db)


def update_role_permissions(
    db: Session, actor: User, role_id: int, permission_codes: list[str], request_id: str | None
) -> Role:
    role = role_by_id(db, role_id)
    if role is None:
        write_auth_audit(
            db, actor_id=actor.id, action="roles.permissions.update", entity_type="role",
            entity_id=str(role_id), result="failure", details={"reason": "not_found"}, request_id=request_id,
        )
        db.commit()
        raise RoleNotFoundError("The selected role does not exist.")
    if role.name == "admin":
        write_auth_audit(
            db, actor_id=actor.id, action="roles.permissions.update", entity_type="role",
            entity_id=str(role.id), result="failure", details={"reason": "built_in_admin_role"}, request_id=request_id,
        )
        db.commit()
        raise RolePermissionError("The built-in administrator role cannot be changed.")
    if len(permission_codes) != len(set(permission_codes)):
        write_auth_audit(
            db, actor_id=actor.id, action="roles.permissions.update", entity_type="role",
            entity_id=str(role.id), result="failure", details={"reason": "duplicate_permission"}, request_id=request_id,
        )
        db.commit()
        raise RolePermissionError("Permission codes must not contain duplicates.")

    permissions = list_permissions(db)
    permission_by_code = {permission.code: permission for permission in permissions}
    unknown = sorted(set(permission_codes) - permission_by_code.keys())
    if unknown:
        write_auth_audit(
            db, actor_id=actor.id, action="roles.permissions.update", entity_type="role",
            entity_id=str(role.id), result="failure", details={"reason": "unknown_permission"}, request_id=request_id,
        )
        db.commit()
        raise RolePermissionError("One or more permission codes are not recognized.")

    previous = {permission.code for permission in role.permissions}
    next_permissions = set(permission_codes)
    role.permissions = [permission_by_code[code] for code in sorted(next_permissions)]
    write_auth_audit(
        db,
        actor_id=actor.id,
        action="roles.permissions.update",
        entity_type="role",
        entity_id=str(role.id),
        result="success",
        details={"changed_permissions": sorted(previous.symmetric_difference(next_permissions))},
        request_id=request_id,
    )
    db.commit()
    db.refresh(role)
    return role


def _audit(
    db: Session,
    *,
    actor_id: int,
    action: str,
    entity_id: str,
    result: str,
    request_id: str | None,
    changed_fields: list[str] | None = None,
) -> None:
    write_auth_audit(
        db,
        actor_id=actor_id,
        action=action,
        entity_id=entity_id,
        result=result,
        details={"changed_fields": changed_fields or []},
        request_id=request_id,
    )


def create_user(
    db: Session, actor: User, request: UserCreateRequest, request_id: str | None
) -> User:
    username = request.username.casefold()
    if user_by_username(db, username):
        _audit(
            db, actor_id=actor.id, action="users.create", entity_id=username,
            result="failure", request_id=request_id, changed_fields=["username_conflict"],
        )
        db.commit()
        raise UserConflictError("A user with that username already exists.")
    role = role_by_id(db, request.role_id)
    if role is None:
        _audit(
            db, actor_id=actor.id, action="users.create", entity_id=username,
            result="failure", request_id=request_id, changed_fields=["invalid_role"],
        )
        db.commit()
        raise RoleNotFoundError("The selected role does not exist.")

    user = User(
        username=username,
        display_name=request.display_name.strip(),
        password_hash=hash_password(request.password),
        role_id=role.id,
        active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        _audit(
            db, actor_id=actor.id, action="users.create", entity_id=username,
            result="failure", request_id=request_id, changed_fields=["username_conflict"],
        )
        db.commit()
        raise UserConflictError("A user with that username already exists.") from exc
    _audit(
        db, actor_id=actor.id, action="users.create", entity_id=str(user.id),
        result="success", request_id=request_id, changed_fields=["username", "display_name", "role_id"],
    )
    db.commit()
    return user


def update_user(
    db: Session,
    actor: User,
    user_id: int,
    request: UserUpdateRequest,
    request_id: str | None,
    *,
    action: str = "users.update",
) -> User:
    user = user_by_id(db, user_id)
    if user is None:
        _audit(
            db, actor_id=actor.id, action=action, entity_id=str(user_id),
            result="failure", request_id=request_id, changed_fields=["not_found"],
        )
        db.commit()
        raise UserNotFoundError("User was not found.")

    changes = request.model_dump(exclude_unset=True)
    if not changes:
        return user
    if "role_id" in changes:
        if changes["role_id"] is None:
            _audit(
                db, actor_id=actor.id, action=action, entity_id=str(user.id),
                result="failure", request_id=request_id, changed_fields=["invalid_role"],
            )
            db.commit()
            raise RoleNotFoundError("A role is required.")
        role = role_by_id(db, changes["role_id"])
        if role is None:
            _audit(
                db, actor_id=actor.id, action=action, entity_id=str(user.id),
                result="failure", request_id=request_id, changed_fields=["invalid_role"],
            )
            db.commit()
            raise RoleNotFoundError("The selected role does not exist.")
    else:
        role = user.role

    removing_admin = (
        user.active
        and user.role.name == "admin"
        and (changes.get("active", True) is False or role.name != "admin")
    )
    if removing_admin and active_admin_count(db) <= 1:
        _audit(
            db, actor_id=actor.id, action=action, entity_id=str(user.id),
            result="failure", request_id=request_id, changed_fields=["last_admin_protection"],
        )
        db.commit()
        raise UserConflictError("The last active administrator cannot be disabled or demoted.")
    if user.id == actor.id and (changes.get("active", True) is False or role.name != "admin"):
        _audit(
            db, actor_id=actor.id, action=action, entity_id=str(user.id),
            result="failure", request_id=request_id, changed_fields=["self_lockout_protection"],
        )
        db.commit()
        raise UserConflictError("Administrators cannot disable or demote their own account.")

    changed_fields = sorted(changes)
    for field, value in changes.items():
        if field == "display_name":
            user.display_name = value.strip()
        elif field == "role_id":
            user.role_id = value
            user.role = role
        elif field == "active":
            user.active = value
    if user.active is False:
        revoke_user_sessions(db, user.id)
    _audit(
        db, actor_id=actor.id, action=action, entity_id=str(user.id),
        result="success", request_id=request_id, changed_fields=changed_fields,
    )
    db.commit()
    db.refresh(user)
    return user


def disable_user(db: Session, actor: User, user_id: int, request_id: str | None) -> None:
    user = user_by_id(db, user_id)
    if user is None:
        _audit(
            db,
            actor_id=actor.id,
            action="users.disable",
            entity_id=str(user_id),
            result="failure",
            request_id=request_id,
            changed_fields=["not_found"],
        )
        db.commit()
        raise UserNotFoundError("User was not found.")
    update_user(
        db,
        actor,
        user_id,
        UserUpdateRequest(active=False),
        request_id,
        action="users.disable",
    )


def reset_user_password(
    db: Session, actor: User, user_id: int, new_password: str, request_id: str | None
) -> None:
    user = user_by_id(db, user_id)
    if user is None:
        _audit(
            db,
            actor_id=actor.id,
            action="users.password.reset",
            entity_id=str(user_id),
            result="failure",
            request_id=request_id,
            changed_fields=["not_found"],
        )
        db.commit()
        raise UserNotFoundError("User was not found.")

    user.password_hash = hash_password(new_password)
    revoke_user_sessions(db, user.id)
    _audit(
        db,
        actor_id=actor.id,
        action="users.password.reset",
        entity_id=str(user.id),
        result="success",
        request_id=request_id,
        changed_fields=["password_hash", "sessions_revoked"],
    )
    db.commit()
