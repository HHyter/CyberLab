"""Validated REST contracts for managed inventory, assets and jobs."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, StringConstraints, model_validator
from typing_extensions import Annotated

AssetType = Literal["server", "workstation", "network_device", "security_appliance", "other"]
Criticality = Literal["unknown", "low", "medium", "high", "critical"]
AssetRegistrationSource = Literal["manual", "virtual_machine"]
VMStatus = Literal["running", "stopped", "paused", "suspended", "transitioning", "unknown", "unavailable"]
VMAction = Literal["start", "graceful_shutdown", "suspend", "resume", "restart"]
Hostname = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=253)]
TagId = Annotated[int, Field(gt=0, strict=True)]
TagIds = Annotated[list[TagId], Field(max_length=50)]


class AssetGroupCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None


class AssetGroupUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one group update field is required.")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Asset group name cannot be cleared.")
        return self


class AssetGroupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime


class AssetTagCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


class AssetTagUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


class AssetTagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    updated_at: datetime


class PageQuery(BaseModel):
    page: int = Field(default=1, ge=1, le=100000)
    page_size: int = Field(default=20, ge=1, le=100)


class AssetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    hostname: Hostname | None = None
    ip_address: IPvAnyAddress | None = None
    asset_type: AssetType
    criticality: Criticality = "unknown"
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    group_id: int | None = Field(default=None, gt=0)
    tag_ids: TagIds = Field(default_factory=list)
    owner_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_network_identity(self):
        if not self.hostname and self.ip_address is None:
            raise ValueError("An asset must include a hostname or IP address.")
        return self


class AssetFromVMCreate(BaseModel):
    """Operator-entered asset metadata; missing guest identity stays unset."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)] | None = None
    hostname: Hostname | None = None
    ip_address: IPvAnyAddress | None = None
    asset_type: AssetType
    criticality: Criticality = "unknown"
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    group_id: int | None = Field(default=None, gt=0)
    tag_ids: TagIds = Field(default_factory=list)
    owner_id: int | None = Field(default=None, gt=0)


class AssetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)] | None = None
    hostname: Hostname | None = None
    ip_address: IPvAnyAddress | None = None
    asset_type: AssetType | None = None
    criticality: Criticality | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] | None = None
    group_id: int | None = Field(default=None, gt=0)
    tag_ids: TagIds | None = None
    owner_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one update field is required.")
        if "tag_ids" in self.model_fields_set and self.tag_ids is None:
            raise ValueError("Tag IDs must be an array; use an empty array to remove all tags.")
        if any(getattr(self, name) is None for name in ("name", "asset_type", "criticality") if name in self.model_fields_set):
            raise ValueError("Asset name, type, and criticality cannot be cleared.")
        return self


class AssetRead(BaseModel):
    id: int
    name: str
    hostname: str | None
    ip_address: str | None
    registration_source: AssetRegistrationSource
    asset_type: AssetType
    criticality: Criticality
    description: str | None
    group_id: int | None
    group: AssetGroupRead | None
    tags: list[AssetTagRead]
    owner_id: int | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime
    linked_vm_id: int | None = None
    linked_vm: "AssetVMRead | None" = None


class AssetVMRead(BaseModel):
    id: int
    provider: str
    provider_available: bool
    provider_observed_at: datetime | None
    identifier: str
    name: str
    display_name: str | None
    os_type: str | None
    observed_status: VMStatus
    raw_state: str | None
    capabilities: list[str]
    observed_at: datetime | None
    stale: bool
    cpu_cores: int | None
    ram_mb: int | None
    disk_gb: int | None


class AssetDetailRead(AssetRead):
    """Asset detail has the same optional VM summary as the register."""


class HostResourceVMRead(BaseModel):
    id: int
    name: str
    display_name: str | None
    provider: str
    observed_status: VMStatus
    observed_at: datetime | None
    stale: bool
    cpu_cores: int | None
    ram_mb: int | None
    disk_gb: int | None


class HostVMResourceTotals(BaseModel):
    discovered_vms: int
    observed_running_vms: int
    fresh_running_vms: int
    known_configured_vcpu: int | None
    vms_with_vcpu: int
    vms_missing_vcpu: int
    known_configured_ram_mb: int | None
    vms_with_ram: int
    vms_missing_ram: int
    known_configured_disk_gb: int | None
    vms_with_disk: int
    vms_missing_disk: int
    fresh_running_known_vcpu: int | None
    fresh_running_known_ram_mb: int | None


class HostProviderRead(BaseModel):
    provider: str
    available: bool
    last_checked_at: datetime | None
    last_error_code: str | None


class HostMonitoringRead(BaseModel):
    captured_at: datetime
    cpu_percent: float | None
    logical_cpu_count: int | None
    memory_percent: float | None
    memory_used_gb: float | None
    memory_available_gb: float | None
    memory_total_gb: float | None
    memory_available_mb: int | None
    storage_used_gb: float | None
    storage_available_gb: float | None
    storage_total_gb: float | None
    inventory: HostVMResourceTotals
    hypervisors: list[HostProviderRead]
    vms: list[HostResourceVMRead]
    total_vms: int
    page: int
    page_size: int


class AssetPage(BaseModel):
    items: list[AssetRead]
    total: int
    page: int
    page_size: int


class VMMetadataUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    os_type: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    criticality: Criticality | None = None
    cpu_cores: int | None = Field(default=None, ge=1, le=512)
    ram_mb: int | None = Field(default=None, ge=1, le=4194304)
    disk_gb: int | None = Field(default=None, ge=1, le=1048576)
    owner_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one update field is required.")
        if "criticality" in self.model_fields_set and self.criticality is None:
            raise ValueError("VM criticality cannot be cleared.")
        return self


class VMRead(BaseModel):
    id: int
    provider: str
    identifier: str
    name: str
    display_name: str | None
    observed_status: VMStatus
    raw_state: str | None
    capabilities: list[str]
    observed_at: datetime | None
    last_seen_at: datetime | None
    stale: bool
    os_type: str | None
    criticality: Criticality
    cpu_cores: int | None
    ram_mb: int | None
    disk_gb: int | None
    owner_id: int | None
    asset: AssetRead | None = None
    created_at: datetime
    updated_at: datetime


class VMPage(BaseModel):
    items: list[VMRead]
    total: int
    page: int
    page_size: int


class ProviderSyncRead(BaseModel):
    provider: str
    available: bool
    complete: bool
    observed_count: int
    status: Literal["succeeded", "partial", "failed"]
    error_code: str | None


class InventorySyncRead(BaseModel):
    providers: list[ProviderSyncRead]
    observed_at: datetime


class VMJobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: VMAction


class VMJobResolveUnconfirmed(BaseModel):
    """Explicit acknowledgement that an ambiguous provider result stays unknown."""

    model_config = ConfigDict(extra="forbid")

    acknowledge_unconfirmed: Literal[True]


class VMJobRead(BaseModel):
    id: UUID
    vm_id: int
    vm_name: str
    vm_provider: str
    vm_identifier: str
    vm_provider_available: bool
    vm_observed_status: VMStatus
    vm_stale: bool
    vm_observed_at: datetime | None
    action: VMAction
    status: Literal["queued", "running", "succeeded", "failed", "cancelled", "uncertain"]
    attempt_count: int
    request_id: str
    state_before: str | None
    state_after: str | None
    result: dict | None
    error_code: str | None
    human_result: str
    duration_ms: int | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class VMJobPage(BaseModel):
    items: list[VMJobRead]
    total: int
    page: int
    page_size: int
