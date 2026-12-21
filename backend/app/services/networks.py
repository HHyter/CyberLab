"""Network inventory use cases; no operation changes OS or hypervisor networking."""

from __future__ import annotations

import ipaddress

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.identity import User
from ..models.networks import IPAddress, Network, NetworkInterface
from ..repositories import auth as auth_repository
from ..repositories import networks as repository
from ..repositories.inventory import vm_by_id
from ..schemas.networks import (
    IPAddressCreate,
    IPAddressUpdate,
    NetworkCreate,
    NetworkInterfaceCreate,
    NetworkInterfaceUpdate,
    NetworkUpdate,
)


class NetworkNotFoundError(LookupError):
    pass


class NetworkConflictError(ValueError):
    pass


class NetworkValidationError(ValueError):
    pass


def _audit(session: Session, actor: User, action: str, entity_type: str, entity_id: int, request_id: str) -> None:
    auth_repository.write_auth_audit(
        session,
        actor_id=actor.id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        result="success",
        details={"changed_fields": ["inventory_record"]},
        request_id=request_id,
    )


def _network(value: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network:
    try:
        return ipaddress.ip_network(str(value), strict=True)
    except ValueError as exc:
        raise NetworkValidationError("CIDR must be a canonical network address and prefix.") from exc


def _validate_gateway(network: ipaddress.IPv4Network | ipaddress.IPv6Network, gateway: object) -> None:
    if gateway is None:
        return
    address = ipaddress.ip_address(str(gateway))
    if address.version != network.version or address not in network:
        raise NetworkValidationError("Gateway must be inside the network CIDR and use the same address family.")


def _validate_address(network: ipaddress.IPv4Network | ipaddress.IPv6Network, address_value: object) -> None:
    address = ipaddress.ip_address(str(address_value))
    if address.version != network.version or address not in network:
        raise NetworkValidationError("IP address must be inside the selected network CIDR and use the same address family.")


def list_networks(session: Session, *, offset: int, limit: int) -> tuple[list[Network], int]:
    return repository.list_networks(session, offset=offset, limit=limit)


def get_network(session: Session, network_id: int) -> Network:
    network = repository.network_by_id(session, network_id)
    if network is None:
        raise NetworkNotFoundError("Network was not found.")
    return network


def create_network(session: Session, actor: User, payload: NetworkCreate, request_id: str) -> Network:
    cidr = _network(payload.cidr)
    _validate_gateway(cidr, payload.gateway)
    network = Network(name=payload.name, cidr=str(cidr), kind=payload.kind, gateway=str(payload.gateway) if payload.gateway else None)
    session.add(network)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("A network with that name already exists.") from exc
    _audit(session, actor, "networks.create", "network", network.id, request_id)
    session.commit()
    return network


def update_network(session: Session, actor: User, network_id: int, payload: NetworkUpdate, request_id: str) -> Network:
    network = repository.network_by_id(session, network_id, lock=True)
    if network is None:
        raise NetworkNotFoundError("Network was not found.")
    target_cidr = _network(payload.cidr if payload.cidr is not None else network.cidr)
    target_gateway = payload.gateway if "gateway" in payload.model_fields_set else network.gateway
    _validate_gateway(target_cidr, target_gateway)
    for address in repository.network_address_rows(session, network.id):
        try:
            _validate_address(target_cidr, address.address)
        except NetworkValidationError as exc:
            raise NetworkConflictError("The CIDR cannot change while assigned IP addresses would fall outside it.") from exc
    if "name" in payload.model_fields_set:
        network.name = payload.name  # type: ignore[assignment]
    if "cidr" in payload.model_fields_set:
        network.cidr = str(target_cidr)
    if "kind" in payload.model_fields_set:
        network.kind = payload.kind  # type: ignore[assignment]
    if "gateway" in payload.model_fields_set:
        network.gateway = str(payload.gateway) if payload.gateway is not None else None
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("A network with that name already exists.") from exc
    _audit(session, actor, "networks.update", "network", network.id, request_id)
    session.commit()
    return network


def delete_network(session: Session, actor: User, network_id: int, request_id: str) -> None:
    network = repository.network_by_id(session, network_id, lock=True)
    if network is None:
        raise NetworkNotFoundError("Network was not found.")
    interfaces, _ = repository.list_interfaces(session, offset=0, limit=1, network_id=network.id, vm_id=None)
    if interfaces:
        raise NetworkConflictError("Remove the linked interface and IP inventory first.")
    session.delete(network)
    _audit(session, actor, "networks.delete", "network", network_id, request_id)
    session.commit()


def list_interfaces(
    session: Session, *, offset: int, limit: int, network_id: int | None, vm_id: int | None
) -> tuple[list[NetworkInterface], int]:
    return repository.list_interfaces(session, offset=offset, limit=limit, network_id=network_id, vm_id=vm_id)


def create_interface(session: Session, actor: User, payload: NetworkInterfaceCreate, request_id: str) -> NetworkInterface:
    network = repository.network_by_id(session, payload.network_id, lock=True)
    vm = vm_by_id(session, payload.vm_id, lock=True)
    if network is None or vm is None:
        raise NetworkNotFoundError("The selected network or active VM was not found.")
    interface = NetworkInterface(vm_id=vm.id, network_id=network.id, name=payload.name)
    session.add(interface)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("That interface name is already registered for the selected VM.") from exc
    _audit(session, actor, "interfaces.create", "network_interface", interface.id, request_id)
    session.commit()
    return repository.interface_by_id(session, interface.id) or interface


def update_interface(session: Session, actor: User, interface_id: int, payload: NetworkInterfaceUpdate, request_id: str) -> NetworkInterface:
    interface = repository.interface_by_id(session, interface_id, lock=True)
    if interface is None:
        raise NetworkNotFoundError("Network interface was not found.")
    interface.name = payload.name
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("That interface name is already registered for the selected VM.") from exc
    _audit(session, actor, "interfaces.update", "network_interface", interface.id, request_id)
    session.commit()
    return repository.interface_by_id(session, interface.id) or interface


def delete_interface(session: Session, actor: User, interface_id: int, request_id: str) -> None:
    interface = repository.interface_by_id(session, interface_id, lock=True)
    if interface is None:
        raise NetworkNotFoundError("Network interface was not found.")
    if repository.interface_ip_count(session, interface.id):
        raise NetworkConflictError("Remove the interface IP addresses before deleting the interface.")
    session.delete(interface)
    _audit(session, actor, "interfaces.delete", "network_interface", interface_id, request_id)
    session.commit()


def list_ip_addresses(
    session: Session, *, offset: int, limit: int, network_id: int | None, interface_id: int | None
) -> tuple[list[IPAddress], int]:
    return repository.list_ip_addresses(session, offset=offset, limit=limit, network_id=network_id, interface_id=interface_id)


def _interface_for_ip(session: Session, interface_id: int) -> tuple[NetworkInterface, Network]:
    interface = repository.interface_by_id(session, interface_id, lock=True)
    if interface is None:
        raise NetworkNotFoundError("Network interface was not found.")
    network = repository.network_by_id(session, interface.network_id, lock=True)
    if network is None:
        raise NetworkNotFoundError("Network was not found.")
    return interface, network


def create_ip_address(session: Session, actor: User, payload: IPAddressCreate, request_id: str) -> IPAddress:
    interface, network = _interface_for_ip(session, payload.interface_id)
    _validate_address(_network(network.cidr), payload.address)
    address = IPAddress(interface_id=interface.id, network_id=interface.network_id, address=str(payload.address))
    session.add(address)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("That IP address is already assigned in this network.") from exc
    _audit(session, actor, "ip_addresses.create", "ip_address", address.id, request_id)
    session.commit()
    return repository.ip_address_by_id(session, address.id) or address


def update_ip_address(session: Session, actor: User, address_id: int, payload: IPAddressUpdate, request_id: str) -> IPAddress:
    address = repository.ip_address_by_id(session, address_id, lock=True)
    if address is None:
        raise NetworkNotFoundError("IP address was not found.")
    interface, network = _interface_for_ip(session, address.interface_id)
    _validate_address(_network(network.cidr), payload.address)
    address.address = str(payload.address)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise NetworkConflictError("That IP address is already assigned in this network.") from exc
    _audit(session, actor, "ip_addresses.update", "ip_address", address.id, request_id)
    session.commit()
    return repository.ip_address_by_id(session, address.id) or address


def delete_ip_address(session: Session, actor: User, address_id: int, request_id: str) -> None:
    address = repository.ip_address_by_id(session, address_id, lock=True)
    if address is None:
        raise NetworkNotFoundError("IP address was not found.")
    session.delete(address)
    _audit(session, actor, "ip_addresses.delete", "ip_address", address_id, request_id)
    session.commit()
