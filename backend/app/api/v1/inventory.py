"""Managed VM inventory and asset REST API."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...models.inventory import Asset, VirtualMachine
from ...repositories import inventory as repository
from ...schemas.inventory import (
    AssetCreate,
    AssetDetailRead,
    AssetFromVMCreate,
    AssetGroupCreate,
    AssetGroupRead,
    AssetGroupUpdate,
    AssetPage,
    AssetRead,
    AssetTagCreate,
    AssetTagRead,
    AssetTagUpdate,
    AssetUpdate,
    AssetVMRead,
    InventorySyncRead,
    ProviderSyncRead,
    VMMetadataUpdate,
    VMPage,
    VMRead,
)
from ...services import inventory as service
from ...services.hypervisors import HypervisorService
from ..v1.dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission
from .hypervisors import get_hypervisor_service

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])
_PAGE_SIZE_MAX = 100


def _asset_vm_read(vm: VirtualMachine) -> AssetVMRead:
    return AssetVMRead(
        id=vm.id,
        provider=vm.hypervisor.kind,
        provider_available=vm.hypervisor.available,
        provider_observed_at=vm.hypervisor.last_checked_at,
        identifier=vm.identifier,
        name=vm.name,
        display_name=vm.display_name,
        os_type=vm.os_type,
        observed_status=vm.observed_status,  # type: ignore[arg-type]
        raw_state=vm.raw_state,
        capabilities=list(vm.capabilities_json),
        observed_at=vm.observed_at,
        stale=vm.stale,
        cpu_cores=vm.cpu_cores,
        ram_mb=vm.ram_mb,
        disk_gb=vm.disk_gb,
    )


def _asset_read(
    asset: Asset, linked_vm_id: int | None = None, *, include_vm_summary: bool = True
) -> AssetRead:
    link = asset.vm_link
    linked_vm = link.vm if link and include_vm_summary else None
    return AssetRead(
        id=asset.id,
        name=asset.name,
        hostname=asset.hostname,
        ip_address=str(asset.ip_address) if asset.ip_address is not None else None,
        registration_source=asset.registration_source,  # type: ignore[arg-type]
        asset_type=asset.asset_type,  # type: ignore[arg-type]
        criticality=asset.criticality,  # type: ignore[arg-type]
        description=asset.description,
        group_id=asset.group_id,
        group=AssetGroupRead(
            id=asset.group.id,
            name=asset.group.name,
            description=asset.group.description,
            created_at=asset.group.created_at,
            updated_at=asset.group.updated_at,
        ) if asset.group else None,
        tags=[
            AssetTagRead(id=tag.id, name=tag.name, created_at=tag.created_at, updated_at=tag.updated_at)
            for tag in asset.tags
        ],
        owner_id=asset.owner_id,
        archived_at=asset.archived_at,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
        linked_vm_id=linked_vm_id if linked_vm_id is not None else (link.vm_id if link else None),
        linked_vm=_asset_vm_read(linked_vm) if linked_vm else None,
    )


def _vm_read(vm: VirtualMachine) -> VMRead:
    link = vm.asset_link
    return VMRead(
        id=vm.id,
        provider=vm.hypervisor.kind,
        identifier=vm.identifier,
        name=vm.name,
        display_name=vm.display_name,
        observed_status=vm.observed_status,  # type: ignore[arg-type]
        raw_state=vm.raw_state,
        capabilities=list(vm.capabilities_json),
        observed_at=vm.observed_at,
        last_seen_at=vm.last_seen_at,
        stale=vm.stale,
        os_type=vm.os_type,
        criticality=vm.criticality,  # type: ignore[arg-type]
        cpu_cores=vm.cpu_cores,
        ram_mb=vm.ram_mb,
        disk_gb=vm.disk_gb,
        owner_id=vm.owner_id,
        asset=_asset_read(link.asset, vm.id, include_vm_summary=False) if link else None,
        created_at=vm.created_at,
        updated_at=vm.updated_at,
    )


def _map_service_error(exc: Exception) -> AuthAPIError:
    if isinstance(exc, service.InventoryNotFoundError):
        return AuthAPIError(404, "not_found", str(exc))
    if isinstance(exc, service.InventoryConflictError):
        return AuthAPIError(409, "conflict", str(exc))
    if isinstance(exc, service.InventoryValidationError):
        return AuthAPIError(422, "invalid_inventory", str(exc))
    return AuthAPIError(503, "inventory_unavailable", "Inventory storage is unavailable.")


@router.get("/vms", response_model=VMPage)
def get_vms(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    search: str | None = Query(default=None, max_length=128),
    provider: Literal["vmware", "virtualbox"] | None = None,
    state: Literal["running", "stopped", "paused", "suspended", "transitioning", "unknown", "unavailable"] | None = None,
    stale: bool | None = None,
    unlinked_only: bool = False,
    sort: Literal["name", "status", "provider", "last_seen", "created"] = "name",
    order: Literal["asc", "desc"] = "asc",
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> VMPage:
    rows, total = repository.list_vms(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        search=search.strip() if search and search.strip() else None,
        provider=provider,
        state=state,
        stale=stale,
        sort=sort,
        descending=order == "desc",
        unlinked_only=unlinked_only,
    )
    return VMPage(items=[_vm_read(row) for row in rows], total=total, page=page, page_size=page_size)


@router.get("/vms/{vm_id}", response_model=VMRead)
def get_vm(
    vm_id: int,
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> VMRead:
    vm = repository.vm_by_id(db, vm_id)
    if vm is None:
        raise AuthAPIError(404, "not_found", "Virtual machine was not found.")
    return _vm_read(vm)


@router.patch("/vms/{vm_id}/metadata", response_model=VMRead)
def patch_vm_metadata(
    vm_id: int,
    payload: VMMetadataUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMRead:
    try:
        return _vm_read(service.update_vm_metadata(db, context.user, vm_id, payload, request_id(request)))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Inventory storage is unavailable.") from exc


@router.delete("/vms/{vm_id}", status_code=204)
def delete_vm(
    vm_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.unregister_vm(db, context.user, vm_id, request_id(request))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Inventory storage is unavailable.") from exc


@router.post("/sync", response_model=InventorySyncRead)
async def refresh_inventory(
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:sync")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
    hypervisors: HypervisorService = Depends(get_hypervisor_service),
) -> InventorySyncRead:
    discovery = await hypervisors.discover()
    try:
        items = service.synchronize_inventory(db, discovery, context.user, request_id(request))
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Inventory refresh could not be stored.") from exc
    return InventorySyncRead(providers=[ProviderSyncRead.model_validate(item) for item in items], observed_at=discovery.observed_at)


@router.get("/assets", response_model=AssetPage)
def get_assets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    search: str | None = Query(default=None, max_length=128),
    asset_type: Literal["server", "workstation", "network_device", "security_appliance", "other"] | None = None,
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> AssetPage:
    rows, total = repository.list_assets(
        db,
        offset=(page - 1) * page_size,
        limit=page_size,
        search=search.strip() if search and search.strip() else None,
        asset_type=asset_type,
    )
    return AssetPage(items=[_asset_read(row, row.vm_link.vm_id if row.vm_link else None) for row in rows], total=total, page=page, page_size=page_size)


@router.get("/asset-groups", response_model=list[AssetGroupRead])
def get_asset_groups(
    limit: int = Query(default=200, ge=1, le=500),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> list[AssetGroupRead]:
    return [AssetGroupRead.model_validate(group, from_attributes=True) for group in repository.list_asset_groups(db, limit=limit)]


@router.post("/asset-groups", response_model=AssetGroupRead, status_code=201)
def post_asset_group(
    payload: AssetGroupCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetGroupRead:
    try:
        return AssetGroupRead.model_validate(service.create_asset_group(db, context.user, payload, request_id(request)))
    except (service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset group storage is unavailable.") from exc


@router.patch("/asset-groups/{group_id}", response_model=AssetGroupRead)
def patch_asset_group(
    group_id: int,
    payload: AssetGroupUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetGroupRead:
    try:
        return AssetGroupRead.model_validate(service.update_asset_group(db, context.user, group_id, payload, request_id(request)))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset group storage is unavailable.") from exc


@router.delete("/asset-groups/{group_id}", status_code=204)
def delete_asset_group(
    group_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.delete_asset_group(db, context.user, group_id, request_id(request))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset group storage is unavailable.") from exc


@router.get("/asset-tags", response_model=list[AssetTagRead])
def get_asset_tags(
    limit: int = Query(default=200, ge=1, le=500),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> list[AssetTagRead]:
    return [AssetTagRead.model_validate(tag, from_attributes=True) for tag in repository.list_asset_tags(db, limit=limit)]


@router.post("/asset-tags", response_model=AssetTagRead, status_code=201)
def post_asset_tag(
    payload: AssetTagCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetTagRead:
    try:
        return AssetTagRead.model_validate(service.create_asset_tag(db, context.user, payload, request_id(request)))
    except (service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset tag storage is unavailable.") from exc


@router.patch("/asset-tags/{tag_id}", response_model=AssetTagRead)
def patch_asset_tag(
    tag_id: int,
    payload: AssetTagUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetTagRead:
    try:
        return AssetTagRead.model_validate(service.update_asset_tag(db, context.user, tag_id, payload, request_id(request)))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset tag storage is unavailable.") from exc


@router.delete("/asset-tags/{tag_id}", status_code=204)
def delete_asset_tag(
    tag_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.delete_asset_tag(db, context.user, tag_id, request_id(request))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset tag storage is unavailable.") from exc


@router.get("/assets/{asset_id}", response_model=AssetDetailRead)
def get_asset(
    asset_id: int,
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> AssetDetailRead:
    asset = repository.asset_by_id(db, asset_id)
    if asset is None:
        raise AuthAPIError(404, "not_found", "Asset was not found.")
    return AssetDetailRead(**_asset_read(asset).model_dump())


@router.post("/assets", response_model=AssetRead, status_code=201)
def post_asset(
    payload: AssetCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetRead:
    try:
        asset = service.create_asset(db, context.user, payload, request_id(request))
        return _asset_read(asset)
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset storage is unavailable.") from exc


@router.post("/vms/{vm_id}/asset", response_model=AssetDetailRead, status_code=201)
def post_asset_from_vm(
    vm_id: int,
    payload: AssetFromVMCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetDetailRead:
    try:
        asset = service.create_asset_from_vm(db, context.user, vm_id, payload, request_id(request))
        return AssetDetailRead(**_asset_read(asset).model_dump())
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset registration could not be stored.") from exc


@router.patch("/assets/{asset_id}", response_model=AssetRead)
def patch_asset(
    asset_id: int,
    payload: AssetUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> AssetRead:
    try:
        return _asset_read(service.update_asset(db, context.user, asset_id, payload, request_id(request)))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset storage is unavailable.") from exc


@router.delete("/assets/{asset_id}", status_code=204)
def delete_asset(
    asset_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.archive_asset(db, context.user, asset_id, request_id(request))
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Asset storage is unavailable.") from exc


@router.post("/vms/{vm_id}/asset/{asset_id}", response_model=VMRead)
def post_vm_asset_link(
    vm_id: int,
    asset_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMRead:
    try:
        service.link_vm_asset(db, context.user, vm_id, asset_id, request_id(request))
        vm = repository.vm_by_id(db, vm_id)
        if vm is None:
            raise service.InventoryNotFoundError("Virtual machine was not found.")
        return _vm_read(vm)
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Inventory storage is unavailable.") from exc


@router.delete("/vms/{vm_id}/asset", response_model=VMRead)
def delete_vm_asset_link(
    vm_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("inventory:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> VMRead:
    try:
        service.unlink_vm_asset(db, context.user, vm_id, request_id(request))
        vm = repository.vm_by_id(db, vm_id)
        if vm is None:
            raise service.InventoryNotFoundError("Virtual machine was not found.")
        return _vm_read(vm)
    except (service.InventoryNotFoundError, service.InventoryConflictError, service.InventoryValidationError) as exc:
        raise _map_service_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "inventory_unavailable", "Inventory storage is unavailable.") from exc
