"""Persisted lab network inventory; these records never configure host networking."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import CIDR, INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base


class Network(Base):
    __tablename__ = "networks"
    __table_args__ = (
        UniqueConstraint("name", name="uq_networks_name"),
        CheckConstraint("length(name) BETWEEN 1 AND 120", name="network_name_length"),
        CheckConstraint("length(kind) BETWEEN 1 AND 32", name="network_kind_length"),
        Index("ix_networks_cidr", "cidr"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    cidr: Mapped[str] = mapped_column(CIDR, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    gateway: Mapped[str | None] = mapped_column(INET, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class NetworkInterface(Base):
    __tablename__ = "network_interfaces"
    __table_args__ = (
        UniqueConstraint("id", "network_id", name="uq_network_interfaces_id_network"),
        UniqueConstraint("vm_id", "name", name="uq_network_interfaces_vm_name"),
        CheckConstraint("length(name) BETWEEN 1 AND 128", name="network_interface_name_length"),
        Index("ix_network_interfaces_network", "network_id"),
        Index("ix_network_interfaces_vm", "vm_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    vm_id: Mapped[int] = mapped_column(ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False)
    network_id: Mapped[int] = mapped_column(ForeignKey("networks.id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    vm = relationship("VirtualMachine", lazy="joined")
    network = relationship("Network", lazy="joined")


class IPAddress(Base):
    __tablename__ = "ip_addresses"
    __table_args__ = (
        ForeignKeyConstraint(
            ["interface_id", "network_id"],
            ["network_interfaces.id", "network_interfaces.network_id"],
            ondelete="RESTRICT",
            name="fk_ip_addresses_interface_network",
        ),
        ForeignKeyConstraint(["network_id"], ["networks.id"], ondelete="RESTRICT", name="fk_ip_addresses_network"),
        UniqueConstraint("network_id", "address", name="uq_ip_addresses_network_address"),
        Index("ix_ip_addresses_interface", "interface_id"),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    interface_id: Mapped[int] = mapped_column(Integer, nullable=False)
    network_id: Mapped[int] = mapped_column(Integer, nullable=False)
    address: Mapped[str] = mapped_column(INET, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    interface = relationship(
        "NetworkInterface",
        foreign_keys=[interface_id, network_id],
        primaryjoin="and_(IPAddress.interface_id == NetworkInterface.id, IPAddress.network_id == NetworkInterface.network_id)",
        lazy="joined",
    )
