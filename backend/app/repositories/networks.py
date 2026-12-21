"""Database queries for persisted lab network inventory."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..models.inventory import VirtualMachine
from ..models.networks import IPAddress, Network, NetworkInterface


def list_networks(session: Session, *, offset: int, limit: int) -> tuple[list[Network], int]:
    total = int(session.scalar(select(func.count()).select_from(Network)) or 0)
    rows = session.scalars(select(Network).order_by(Network.name, Network.id).offset(offset).limit(limit)).all()
    return list(rows), total


def network_by_id(session: Session, network_id: int, *, lock: bool = False) -> Network | None:
    statement = select(Network).where(Network.id == network_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def list_interfaces(
    session: Session, *, offset: int, limit: int, network_id: int | None, vm_id: int | None
) -> tuple[list[NetworkInterface], int]:
    statement = (
        select(NetworkInterface)
        .options(joinedload(NetworkInterface.vm), joinedload(NetworkInterface.network))
        .join(VirtualMachine, NetworkInterface.vm_id == VirtualMachine.id)
    )
    if network_id is not None:
        statement = statement.where(NetworkInterface.network_id == network_id)
    if vm_id is not None:
        statement = statement.where(NetworkInterface.vm_id == vm_id)
    total = int(session.scalar(select(func.count()).select_from(statement.subquery()) ) or 0)
    rows = session.execute(
        statement.order_by(NetworkInterface.id).offset(offset).limit(limit)
    ).unique().scalars().all()
    return list(rows), total


def interface_by_id(session: Session, interface_id: int, *, lock: bool = False) -> NetworkInterface | None:
    statement = (
        select(NetworkInterface)
        .options(joinedload(NetworkInterface.vm), joinedload(NetworkInterface.network))
        .where(NetworkInterface.id == interface_id)
    )
    if lock:
        statement = statement.with_for_update(of=NetworkInterface)
    return session.execute(statement).unique().scalar_one_or_none()


def interface_ip_count(session: Session, interface_id: int) -> int:
    return int(session.scalar(select(func.count()).select_from(IPAddress).where(IPAddress.interface_id == interface_id)) or 0)


def list_ip_addresses(
    session: Session, *, offset: int, limit: int, network_id: int | None, interface_id: int | None
) -> tuple[list[IPAddress], int]:
    statement = select(IPAddress).options(
        joinedload(IPAddress.interface).joinedload(NetworkInterface.vm),
        joinedload(IPAddress.interface).joinedload(NetworkInterface.network),
    )
    if network_id is not None:
        statement = statement.where(IPAddress.network_id == network_id)
    if interface_id is not None:
        statement = statement.where(IPAddress.interface_id == interface_id)
    total = int(session.scalar(select(func.count()).select_from(statement.subquery())) or 0)
    rows = session.execute(
        statement.order_by(IPAddress.network_id, IPAddress.address, IPAddress.id).offset(offset).limit(limit)
    ).unique().scalars().all()
    return list(rows), total


def ip_address_by_id(session: Session, address_id: int, *, lock: bool = False) -> IPAddress | None:
    statement = (
        select(IPAddress)
        .options(
            joinedload(IPAddress.interface).joinedload(NetworkInterface.vm),
            joinedload(IPAddress.interface).joinedload(NetworkInterface.network),
        )
        .where(IPAddress.id == address_id)
    )
    if lock:
        statement = statement.with_for_update(of=IPAddress)
    return session.execute(statement).unique().scalar_one_or_none()


def network_address_rows(session: Session, network_id: int) -> list[IPAddress]:
    return list(session.scalars(select(IPAddress).where(IPAddress.network_id == network_id)).all())
