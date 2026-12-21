"""Application services for bounded discovery and serialized VM lifecycle requests."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from ..integrations.hypervisor_contracts import (
    ActionResult,
    Capability,
    HypervisorError,
    HypervisorProvider,
    LifecycleAction,
    Observation,
    ProviderInfo,
    ProviderKind,
    ProviderSnapshot,
    VMIdentity,
    VMState,
)


@dataclass(frozen=True, slots=True)
class HypervisorDiscovery:
    providers: tuple[ProviderInfo, ...]
    snapshots: tuple[ProviderSnapshot, ...]
    observations: tuple[Observation, ...]
    observed_at: datetime
    complete: bool


class HypervisorService:
    def __init__(
        self,
        providers: Mapping[ProviderKind, HypervisorProvider],
        *,
        restart_stop_timeout_seconds: float = 60.0,
        restart_poll_interval_seconds: float = 1.0,
    ) -> None:
        self.providers = dict(providers)
        self._locks: dict[tuple[ProviderKind, str], asyncio.Lock] = {}
        self._cache: dict[tuple[ProviderKind, str], Observation] = {}
        self._provider_info: dict[ProviderKind, ProviderInfo] = {}
        self.restart_stop_timeout_seconds = max(0.0, restart_stop_timeout_seconds)
        self.restart_poll_interval_seconds = max(0.01, restart_poll_interval_seconds)

    async def discover(self) -> HypervisorDiscovery:
        async def inspect(provider: HypervisorProvider) -> tuple[ProviderInfo, ProviderSnapshot]:
            try:
                info = await provider.detect()
            except Exception:
                info = ProviderInfo(provider.kind, False, None, frozenset(), "provider_unavailable")
                return info, ProviderSnapshot(provider.kind, False, (), datetime.now(UTC), False, "provider_unavailable")
            if not info.available:
                snapshot = ProviderSnapshot(provider.kind, False, (), datetime.now(UTC), False, info.reason)
                return info, snapshot
            try:
                snapshot = await provider.discover()
                if not snapshot.complete and snapshot.error_code:
                    info = ProviderInfo(info.provider, info.available, info.version, info.capabilities, snapshot.error_code)
                elif not snapshot.complete and info.reason is None:
                    info = ProviderInfo(info.provider, info.available, info.version, info.capabilities, "partial_inventory")
                return info, snapshot
            except Exception:
                info = ProviderInfo(provider.kind, True, info.version, info.capabilities, "provider_query_failed")
                snapshot = ProviderSnapshot(provider.kind, True, (), datetime.now(UTC), False, "provider_query_failed")
                return info, snapshot

        pairs = await asyncio.gather(
            *(
                inspect(self.providers[kind])
                if kind in self.providers
                else asyncio.sleep(
                    0,
                    result=(
                        ProviderInfo(kind, False, None, frozenset(), "provider_missing"),
                        ProviderSnapshot(kind, False, (), datetime.now(UTC), False, "provider_missing"),
                    ),
                )
                for kind in ProviderKind
            )
        )
        providers = tuple(pair[0] for pair in pairs)
        self._provider_info = {info.provider: info for info in providers}
        snapshots = tuple(pair[1] for pair in pairs)
        seen: set[tuple[ProviderKind, str]] = set()
        observations: list[Observation] = []
        self._cache.clear()
        for snapshot in snapshots:
            for observation in snapshot.observations:
                key = (observation.identity.provider, observation.identity.external_id)
                if key in seen:
                    continue
                seen.add(key)
                observations.append(observation)
                self._cache[key] = observation
        complete = all(snapshot.complete for snapshot in snapshots)
        observed_at = max((snapshot.observed_at for snapshot in snapshots), default=datetime.now(UTC))
        return HypervisorDiscovery(providers, snapshots, tuple(observations), observed_at, complete)

    async def perform(
        self,
        identity: VMIdentity,
        action: LifecycleAction,
        *,
        expected_state: str | None = None,
        before_dispatch: Callable[[], None] | None = None,
    ) -> ActionResult:
        if not isinstance(action, LifecycleAction):
            raise HypervisorError("unsupported_action")
        provider = self.providers.get(identity.provider)
        if provider is None:
            raise HypervisorError("provider_unsupported")
        key = (identity.provider, identity.external_id)
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            # Refresh through the read-only adapters so callers cannot target an
            # arbitrary VM identifier or act on a stale state observation.
            discovery = await self.discover()
            snapshot = next((item for item in discovery.snapshots if item.provider is identity.provider), None)
            if snapshot is None or not snapshot.available or not snapshot.complete:
                raise HypervisorError("incomplete_inventory")
            observation = self._cache.get(key)
            if observation is None:
                raise HypervisorError("target_not_found")
            required_capability = {
                LifecycleAction.START: Capability.START,
                LifecycleAction.GRACEFUL_SHUTDOWN: Capability.GRACEFUL_SHUTDOWN,
                LifecycleAction.SUSPEND: Capability.SUSPEND,
                LifecycleAction.RESUME: Capability.RESUME,
                LifecycleAction.RESTART: Capability.RESTART,
            }[action]
            info = self._provider_info.get(identity.provider)
            if info is None or required_capability not in info.capabilities:
                raise HypervisorError("unsupported_action")
            if expected_state is not None and observation.state.value != expected_state:
                raise HypervisorError("state_changed_before_dispatch")
            self._validate_transition(observation.state, action)
            if before_dispatch is not None:
                before_dispatch()
            if action is LifecycleAction.RESTART:
                # A restart is a strict graceful composite. Never issue hard
                # reset/stop: start only after a complete provider scan positively
                # observes the same VM as stopped.
                try:
                    await provider.execute(
                        observation, LifecycleAction.GRACEFUL_SHUTDOWN, before_dispatch=before_dispatch
                    )
                except HypervisorError as exc:
                    if exc.code == "provider_action_failed":
                        raise HypervisorError("state_verification_pending") from exc
                    raise
                stop_observation = await self._wait_for_stopped(provider, identity)
                try:
                    await provider.execute(stop_observation, LifecycleAction.START, before_dispatch=before_dispatch)
                except HypervisorError as exc:
                    raise HypervisorError("state_verification_pending") from exc
            else:
                await provider.execute(observation, action, before_dispatch=before_dispatch)
            expected_state = {
                LifecycleAction.START: VMState.RUNNING,
                LifecycleAction.GRACEFUL_SHUTDOWN: VMState.STOPPED,
                LifecycleAction.SUSPEND: VMState.SUSPENDED,
                LifecycleAction.RESUME: VMState.RUNNING,
                LifecycleAction.RESTART: VMState.RUNNING,
            }[action]
            verified: Observation | None = None
            for attempt in range(4):
                try:
                    refreshed = await provider.discover()
                except Exception:
                    # A failed post-dispatch read is a verification problem,
                    # not evidence that the lifecycle command itself failed.
                    refreshed = None
                verified = next(
                    (item for item in refreshed.observations if item.identity.external_id == identity.external_id),
                    None,
                ) if refreshed is not None and refreshed.available and refreshed.complete else None
                if verified and verified.state is expected_state:
                    self._cache[key] = verified
                    return ActionResult(
                        identity,
                        action,
                        True,
                        True,
                        verified.state,
                        verified.observed_at,
                        raw_state=verified.raw_state,
                    )
                if attempt < 3:
                    await asyncio.sleep(0.2)
            state = verified.state if verified else VMState.UNKNOWN
            if verified:
                self._cache[key] = verified
            return ActionResult(
                identity,
                action,
                True,
                False,
                state,
                datetime.now(UTC),
                "state_verification_pending",
                raw_state=verified.raw_state if verified else None,
            )

    async def _wait_for_stopped(self, provider: HypervisorProvider, identity: VMIdentity) -> Observation:
        deadline = asyncio.get_running_loop().time() + self.restart_stop_timeout_seconds
        while True:
            try:
                snapshot = await provider.discover()
            except Exception:
                snapshot = None
            if snapshot is not None and snapshot.available and snapshot.complete:
                observation = next((item for item in snapshot.observations if item.identity == identity), None)
                if observation is not None and observation.state is VMState.STOPPED:
                    self._cache[(identity.provider, identity.external_id)] = observation
                    return observation
            now = asyncio.get_running_loop().time()
            if now >= deadline:
                raise HypervisorError("state_verification_pending")
            await asyncio.sleep(min(self.restart_poll_interval_seconds, deadline - now))

    @staticmethod
    def _validate_transition(state: VMState, action: LifecycleAction) -> None:
        allowed = {
            LifecycleAction.START: {VMState.STOPPED},
            LifecycleAction.GRACEFUL_SHUTDOWN: {VMState.RUNNING},
            LifecycleAction.SUSPEND: {VMState.RUNNING},
            LifecycleAction.RESUME: {VMState.SUSPENDED, VMState.PAUSED},
            LifecycleAction.RESTART: {VMState.RUNNING},
        }
        if state not in allowed[action]:
            raise HypervisorError("invalid_transition")
