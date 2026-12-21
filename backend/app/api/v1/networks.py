"""REST API for persisted lab network inventory."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...models.networks import IPAddress, Network, NetworkInterface
from ...schemas.networks import (
    IPAddressCreate,
    IPAddressPage,
    IPAddressRead,
    IPAddressUpdate,
    NetworkCreate,
    NetworkInterfaceCreate,
    NetworkInterfacePage,
    NetworkInterfaceRead,
    NetworkInterfaceUpdate,
    NetworkPage,
    NetworkRead,
    NetworkUpdate,
)
from ...services import networks as service
from .dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1", tags=["network-inventory"])
_PAGE_SIZE_MAX = 100


def _map_error(exc: Exception) -> AuthAPIError:
    if isinstance(exc, service.NetworkNotFoundError):
        return AuthAPIError(404, "not_found", str(exc))
    if isinstance(exc, service.NetworkConflictError):
        return AuthAPIError(409, "conflict", str(exc))
    if isinstance(exc, service.NetworkValidationError):
        return AuthAPIError(422, "invalid_network", str(exc))
    return AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.")


def _network_read(network: Network) -> NetworkRead:
    return NetworkRead(
        id=network.id,
        name=network.name,
        cidr=str(network.cidr),
        kind=network.kind,
        gateway=str(network.gateway) if network.gateway is not None else None,
        created_at=network.created_at,
        updated_at=network.updated_at,
    )


def _interface_read(interface: NetworkInterface) -> NetworkInterfaceRead:
    return NetworkInterfaceRead(
        id=interface.id,
        vm_id=interface.vm_id,
        vm_name=interface.vm.display_name or interface.vm.name,
        network_id=interface.network_id,
        network_name=interface.network.name,
        name=interface.name,
        created_at=interface.created_at,
    )


def _ip_read(address: IPAddress) -> IPAddressRead:
    interface = address.interface
    network = interface.network
    return IPAddressRead(
        id=address.id,
        interface_id=interface.id,
        interface_name=interface.name,
        vm_id=interface.vm_id,
        vm_name=interface.vm.display_name or interface.vm.name,
        network_id=network.id,
        network_name=network.name,
        cidr=str(network.cidr),
        address=str(address.address),
        created_at=address.created_at,
    )


@router.get("/networks", response_model=NetworkPage)
def get_networks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> NetworkPage:
    rows, total = service.list_networks(db, offset=(page - 1) * page_size, limit=page_size)
    return NetworkPage(items=[_network_read(row) for row in rows], total=total, page=page, page_size=page_size)


@router.get("/networks/{network_id}", response_model=NetworkRead)
def get_network(
    network_id: int,
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> NetworkRead:
    try:
        return _network_read(service.get_network(db, network_id))
    except service.NetworkNotFoundError as exc:
        raise _map_error(exc) from exc


@router.post("/networks", response_model=NetworkRead, status_code=201)
def post_network(
    payload: NetworkCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> NetworkRead:
    try:
        return _network_read(service.create_network(db, context.user, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.patch("/networks/{network_id}", response_model=NetworkRead)
def patch_network(
    network_id: int,
    payload: NetworkUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> NetworkRead:
    try:
        return _network_read(service.update_network(db, context.user, network_id, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.delete("/networks/{network_id}", status_code=204)
def remove_network(
    network_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.delete_network(db, context.user, network_id, request_id(request))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.get("/interfaces", response_model=NetworkInterfacePage)
def get_interfaces(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    network_id: int | None = Query(default=None, ge=1),
    vm_id: int | None = Query(default=None, ge=1),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> NetworkInterfacePage:
    rows, total = service.list_interfaces(
        db, offset=(page - 1) * page_size, limit=page_size, network_id=network_id, vm_id=vm_id
    )
    return NetworkInterfacePage(items=[_interface_read(row) for row in rows], total=total, page=page, page_size=page_size)


@router.post("/interfaces", response_model=NetworkInterfaceRead, status_code=201)
def post_interface(
    payload: NetworkInterfaceCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> NetworkInterfaceRead:
    try:
        return _interface_read(service.create_interface(db, context.user, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.patch("/interfaces/{interface_id}", response_model=NetworkInterfaceRead)
def patch_interface(
    interface_id: int,
    payload: NetworkInterfaceUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> NetworkInterfaceRead:
    try:
        return _interface_read(service.update_interface(db, context.user, interface_id, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.delete("/interfaces/{interface_id}", status_code=204)
def remove_interface(
    interface_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.delete_interface(db, context.user, interface_id, request_id(request))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.get("/ip-addresses", response_model=IPAddressPage)
def get_ip_addresses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=_PAGE_SIZE_MAX),
    network_id: int | None = Query(default=None, ge=1),
    interface_id: int | None = Query(default=None, ge=1),
    _: AuthContext = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_session),
) -> IPAddressPage:
    rows, total = service.list_ip_addresses(
        db, offset=(page - 1) * page_size, limit=page_size, network_id=network_id, interface_id=interface_id
    )
    return IPAddressPage(items=[_ip_read(row) for row in rows], total=total, page=page, page_size=page_size)


@router.post("/ip-addresses", response_model=IPAddressRead, status_code=201)
def post_ip_address(
    payload: IPAddressCreate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> IPAddressRead:
    try:
        return _ip_read(service.create_ip_address(db, context.user, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.patch("/ip-addresses/{address_id}", response_model=IPAddressRead)
def patch_ip_address(
    address_id: int,
    payload: IPAddressUpdate,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> IPAddressRead:
    try:
        return _ip_read(service.update_ip_address(db, context.user, address_id, payload, request_id(request)))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc


@router.delete("/ip-addresses/{address_id}", status_code=204)
def remove_ip_address(
    address_id: int,
    request: Request,
    context: AuthContext = Depends(require_permission("networks:manage")),
    _: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
) -> None:
    try:
        service.delete_ip_address(db, context.user, address_id, request_id(request))
    except (service.NetworkNotFoundError, service.NetworkConflictError, service.NetworkValidationError) as exc:
        raise _map_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise AuthAPIError(503, "network_inventory_unavailable", "Network inventory storage is unavailable.") from exc
