"""Authenticated read-only provider discovery and explicitly requested VM actions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...integrations.hypervisor_adapters import create_adapters
from ...integrations.hypervisor_contracts import HypervisorError, LifecycleAction, ProviderKind, VMIdentity
from ...repositories.auth import write_auth_audit
from ...schemas.hypervisors import (
    HypervisorDiscoveryRead,
    LifecycleRequest,
    LifecycleResultRead,
    ProviderStatusRead,
    VMObservationRead,
)
from ...services.hypervisors import HypervisorService
from ..v1.dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1/hypervisors", tags=["hypervisors"])
_service = HypervisorService(create_adapters())


def get_hypervisor_service() -> HypervisorService:
    return _service


@router.get("", response_model=HypervisorDiscoveryRead)
async def discover_hypervisors(
    _: AuthContext = Depends(require_permission("inventory:read")),
    service: HypervisorService = Depends(get_hypervisor_service),
) -> HypervisorDiscoveryRead:
    discovery = await service.discover()
    providers = [
        ProviderStatusRead(
            provider=item.provider,
            available=item.available,
            version=item.version,
            capabilities=sorted(item.capabilities, key=lambda capability: capability.value),
            reason=item.reason,
        )
        for item in discovery.providers
    ]
    items = [
        VMObservationRead(
            provider=item.identity.provider,
            external_id=item.identity.external_id,
            name=item.name,
            state=item.state,
            raw_state=item.raw_state,
            observed_at=item.observed_at,
        )
        for item in discovery.observations
    ]
    return HypervisorDiscoveryRead(
        providers=providers,
        items=items,
        observed_at=discovery.observed_at,
        complete=discovery.complete,
    )


@router.post("/{provider}/{external_id}/actions", response_model=LifecycleResultRead)
async def lifecycle_action(
    provider: ProviderKind,
    external_id: str,
    payload: LifecycleRequest,
    request: Request,
    context: AuthContext = Depends(require_permission("vm:operate")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
    service: HypervisorService = Depends(get_hypervisor_service),
) -> LifecycleResultRead:
    if not external_id or len(external_id) > 128 or any(ord(char) < 32 for char in external_id):
        raise AuthAPIError(422, "invalid_target", "The virtual machine identifier is invalid.")
    correlation_id = request_id(request)
    identity = VMIdentity(provider, external_id)
    try:
        outcome = await service.perform(identity, payload.action)
    except HypervisorError as exc:
        _write_lifecycle_audit(
            db,
            context,
            identity,
            payload.action,
            "failed",
            exc.code,
            correlation_id,
        )
        status = {
            "target_not_found": 404,
            "invalid_target": 422,
            "invalid_transition": 409,
            "unsupported_action": 422,
            "provider_unsupported": 409,
            "provider_missing": 503,
            "provider_invalid": 503,
            "provider_unavailable": 503,
            "provider_timeout": 504,
            "provider_action_failed": 502,
        }.get(exc.code, 502)
        raise AuthAPIError(status, exc.code, "The hypervisor operation could not be completed.") from exc
    except Exception as exc:
        _write_lifecycle_audit(
            db,
            context,
            identity,
            payload.action,
            "failed",
            "provider_error",
            correlation_id,
        )
        raise AuthAPIError(502, "provider_error", "The hypervisor operation could not be completed.") from exc

    _write_lifecycle_audit(
        db,
        context,
        identity,
        payload.action,
        "accepted" if outcome.accepted else "unchanged",
        outcome.error_code,
        correlation_id,
    )
    return LifecycleResultRead(
        provider=outcome.identity.provider,
        external_id=outcome.identity.external_id,
        action=outcome.action,
        accepted=outcome.accepted,
        completed=outcome.completed,
        state=outcome.state,
        observed_at=outcome.observed_at,
        error_code=outcome.error_code,
    )


def _write_lifecycle_audit(
    db: Session,
    context: AuthContext,
    identity: VMIdentity,
    action: LifecycleAction,
    result: str,
    error_code: str | None,
    correlation_id: str,
) -> None:
    try:
        write_auth_audit(
            db,
            actor_id=context.user.id,
            action=f"vm.{action.value}",
            entity_type="virtual_machine",
            entity_id=identity.external_id,
            result=result,
            details={"provider": identity.provider.value, "error_code": error_code},
            request_id=correlation_id,
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "audit_unavailable", "The audit record could not be stored.") from exc
