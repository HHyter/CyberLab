"""Validated API schemas for persisted network inventory."""

import ipaddress
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, StringConstraints, field_validator, model_validator

NetworkName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
NetworkKind = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
InterfaceName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]


class NetworkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NetworkName
    cidr: str = Field(min_length=3, max_length=43)
    kind: NetworkKind
    gateway: IPvAnyAddress | None = None

    @field_validator("cidr")
    @classmethod
    def strict_cidr(cls, value: str) -> str:
        try:
            return str(ipaddress.ip_network(value.strip(), strict=True))
        except ValueError as exc:
            raise ValueError("CIDR must be a canonical network address and prefix.") from exc


class NetworkUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NetworkName | None = None
    cidr: str | None = Field(default=None, min_length=3, max_length=43)
    kind: NetworkKind | None = None
    gateway: IPvAnyAddress | None = None

    @field_validator("cidr")
    @classmethod
    def strict_cidr(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            return str(ipaddress.ip_network(value.strip(), strict=True))
        except ValueError as exc:
            raise ValueError("CIDR must be a canonical network address and prefix.") from exc

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one update field is required.")
        if any(getattr(self, field) is None for field in ("name", "cidr", "kind") if field in self.model_fields_set):
            raise ValueError("Network name, CIDR and kind cannot be cleared.")
        return self


class NetworkRead(BaseModel):
    id: int
    name: str
    cidr: str
    kind: str
    gateway: str | None
    created_at: datetime
    updated_at: datetime


class NetworkPage(BaseModel):
    items: list[NetworkRead]
    total: int
    page: int
    page_size: int


class NetworkInterfaceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vm_id: int = Field(gt=0)
    network_id: int = Field(gt=0)
    name: InterfaceName


class NetworkInterfaceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: InterfaceName


class NetworkInterfaceRead(BaseModel):
    id: int
    vm_id: int
    vm_name: str
    network_id: int
    network_name: str
    name: str
    created_at: datetime


class NetworkInterfacePage(BaseModel):
    items: list[NetworkInterfaceRead]
    total: int
    page: int
    page_size: int


class IPAddressCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interface_id: int = Field(gt=0)
    address: IPvAnyAddress


class IPAddressUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    address: IPvAnyAddress


class IPAddressRead(BaseModel):
    id: int
    interface_id: int
    interface_name: str
    vm_id: int
    vm_name: str
    network_id: int
    network_name: str
    cidr: str
    address: str
    created_at: datetime


class IPAddressPage(BaseModel):
    items: list[IPAddressRead]
    total: int
    page: int
    page_size: int
