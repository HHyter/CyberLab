"""Typed contracts shared by local hypervisor adapters and services."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Protocol


class ProviderKind(StrEnum):
    VMWARE = "vmware"
    VIRTUALBOX = "virtualbox"


class VMState(StrEnum):
    RUNNING = "running"
    STOPPED = "stopped"
    PAUSED = "paused"
    SUSPENDED = "suspended"
    TRANSITIONING = "transitioning"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class Capability(StrEnum):
    DISCOVER = "discover"
    START = "start"
    GRACEFUL_SHUTDOWN = "graceful_shutdown"
    SUSPEND = "suspend"
    RESUME = "resume"
    RESTART = "restart"


class LifecycleAction(StrEnum):
    START = "start"
    GRACEFUL_SHUTDOWN = "graceful_shutdown"
    SUSPEND = "suspend"
    RESUME = "resume"
    RESTART = "restart"


@dataclass(frozen=True, slots=True)
class VMIdentity:
    provider: ProviderKind
    external_id: str


@dataclass(frozen=True, slots=True)
class Observation:
    identity: VMIdentity
    name: str
    state: VMState
    raw_state: str
    observed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    target_ref: str = field(default="", repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class ProviderInfo:
    provider: ProviderKind
    available: bool
    version: str | None
    capabilities: frozenset[Capability]
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderSnapshot:
    provider: ProviderKind
    available: bool
    observations: tuple[Observation, ...]
    observed_at: datetime
    complete: bool
    error_code: str | None = None


@dataclass(frozen=True, slots=True)
class ActionResult:
    identity: VMIdentity
    action: LifecycleAction
    accepted: bool
    completed: bool
    state: VMState
    observed_at: datetime
    error_code: str | None = None
    raw_state: str | None = None


class HypervisorError(RuntimeError):
    """Canonical, sanitized provider failure."""

    def __init__(self, code: str, message: str = "The hypervisor operation could not be completed.") -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


class HypervisorProvider(Protocol):
    """Provider boundary: CLI details stay behind this contract."""

    kind: ProviderKind

    async def detect(self) -> ProviderInfo: ...

    async def discover(self) -> ProviderSnapshot: ...

    async def execute(
        self,
        observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None: ...


def normalize_state(provider: ProviderKind, raw_state: str) -> VMState:
    """Map known native state strings; preserve unknown values as unknown."""
    value = raw_state.strip().strip('"').casefold().replace("_", " ").replace("-", " ")
    if provider is ProviderKind.VMWARE:
        if value in {"running", "powered on", "poweredon", "on"}:
            return VMState.RUNNING
        if value in {"powered off", "poweredoff", "stopped", "off"}:
            return VMState.STOPPED
        if value in {"suspended", "suspend"}:
            return VMState.SUSPENDED
        if value in {"pausing", "starting", "stopping", "resuming"}:
            return VMState.TRANSITIONING
    else:
        if value in {"running"}:
            return VMState.RUNNING
        if value in {"poweroff", "powered off", "aborted", "stopped"}:
            return VMState.STOPPED
        if value in {"paused"}:
            return VMState.PAUSED
        if value in {"saved"}:
            return VMState.SUSPENDED
        if value in {"starting", "stopping", "saving", "restoring", "teleporting", "live snapshotting"}:
            return VMState.TRANSITIONING
    if value in {"unknown", "inaccessible"}:
        return VMState.UNKNOWN
    if value == "unavailable":
        return VMState.UNAVAILABLE
    return VMState.UNKNOWN
