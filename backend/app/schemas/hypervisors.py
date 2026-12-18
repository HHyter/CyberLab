"""Public API schemas for provider health, inventory and lifecycle jobs."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ..integrations.hypervisor_contracts import Capability, LifecycleAction, ProviderKind, VMState


class ProviderStatusRead(BaseModel):
    provider: ProviderKind
    available: bool
    version: str | None
    capabilities: list[Capability]
    reason: str | None


class VMObservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: ProviderKind
    external_id: str
    name: str
    state: VMState
    raw_state: str
    observed_at: datetime


class HypervisorDiscoveryRead(BaseModel):
    providers: list[ProviderStatusRead]
    items: list[VMObservationRead]
    observed_at: datetime
    complete: bool


class LifecycleRequest(BaseModel):
    action: LifecycleAction


class LifecycleResultRead(BaseModel):
    provider: ProviderKind
    external_id: str
    action: LifecycleAction
    accepted: bool
    completed: bool
    state: VMState
    observed_at: datetime
    error_code: str | None
