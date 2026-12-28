"""Read-only inventory and explicit lifecycle adapters for VMware and VirtualBox."""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from starlette.concurrency import run_in_threadpool

from .command_runner import LIFECYCLE_ACTION_TIMEOUT_SECONDS, CommandRunner, ResolvedExecutable, Runner
from .hypervisor_contracts import (
    HypervisorError,
    LifecycleAction,
    Observation,
    ProviderInfo,
    ProviderKind,
    ProviderSnapshot,
    VMIdentity,
    VMState,
    normalize_state,
)
from .provider_discovery import ExecutableResolver, ProviderRegistry

MAX_INVENTORY_ITEMS = 200
MAX_VMSTATE_QUERIES = 64
VMSTATE_QUERY_CONCURRENCY = 8
MAX_SCAN_ENTRIES = 50_000
MAX_SCAN_SECONDS = 5.0
MAX_VMX_BYTES = 4 * 1024 * 1024
MAX_VM_DIRECTORY_STATE_ENTRIES = 4096


class LocalHypervisorAdapter:
    kind: ProviderKind

    def __init__(self, registry: ProviderRegistry, runner: Runner) -> None:
        self.registry = registry
        self.runner = runner

    async def detect(self) -> ProviderInfo:
        info, _ = await run_in_threadpool(self.registry.detect, self.kind)
        return info

    async def _resolved(self) -> tuple[ProviderInfo, ResolvedExecutable]:
        info, executable = await run_in_threadpool(self.registry.detect, self.kind)
        if not info.available or executable is None:
            raise HypervisorError(info.reason or "provider_unavailable")
        return info, executable

    async def discover(self) -> ProviderSnapshot:
        raise NotImplementedError

    async def execute(
        self,
        observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        raise NotImplementedError


class VMwareAdapter(LocalHypervisorAdapter):
    kind = ProviderKind.VMWARE

    async def discover(self) -> ProviderSnapshot:
        observed_at = datetime.now(UTC)
        try:
            _, executable = await self._resolved()
            roots, root_error = self._inventory_roots()
            listing = await run_in_threadpool(self.runner.run, executable, ["-T", "ws", "list"])
            if listing.returncode != 0 or listing.truncated:
                return ProviderSnapshot(self.kind, True, (), observed_at, False, "provider_query_failed")
            lines = listing.stdout.splitlines()
            if not lines or not re.fullmatch(r"Total running VMs:\s*\d+", lines[0].strip(), re.IGNORECASE):
                return ProviderSnapshot(self.kind, True, (), observed_at, False, "provider_malformed_output")
            running: set[Path] = set()
            complete = not root_error
            for line in lines[1:]:
                raw_path = line.strip().strip('"')
                if not raw_path:
                    continue
                candidate = self._canonical_vmx(raw_path, roots)
                if candidate is not None:
                    running.add(candidate)
                else:
                    complete = False

            paths: set[Path] = set(running)
            if roots:
                scanned, scan_complete = await run_in_threadpool(self._scan_inventory_roots, roots)
                paths.update(scanned)
                complete = complete and scan_complete
            prepared: list[tuple[Path, str, str, str | None]] = []
            for path in sorted(paths, key=lambda item: str(item).casefold()):
                metadata = self._parse_vmx(path)
                if metadata is None:
                    complete = False
                    continue
                name, provider_id, checkpoint_state = metadata
                external_id = provider_id or hashlib.sha256(str(path).casefold().encode("utf-8")).hexdigest()
                prepared.append((path, name, external_id, checkpoint_state))

            # Only infer a local stopped/suspended state after both provider inventory
            # and every VMX identity have been validated. A partial scan must fail closed.
            state_evidence_allowed = complete
            observations: list[Observation] = []
            for path, name, external_id, checkpoint_state in prepared:
                if path in running:
                    state, raw_state = VMState.RUNNING, "listed-running"
                else:
                    state, raw_state = self._state_from_vmx_evidence(
                        path,
                        checkpoint_state,
                        inventory_complete=state_evidence_allowed,
                    )
                observations.append(
                    Observation(VMIdentity(self.kind, external_id), name, state, raw_state, observed_at, str(path))
                )
            error_code = (
                "inventory_root_invalid"
                if root_error
                else "partial_inventory"
                if not complete
                else None
            )
            return ProviderSnapshot(
                self.kind,
                True,
                tuple(observations),
                observed_at,
                complete,
                error_code,
            )
        except HypervisorError as exc:
            return ProviderSnapshot(self.kind, False, (), observed_at, False, exc.code)

    async def execute(
        self,
        observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        if observation.identity.provider is not self.kind or not observation.target_ref:
            raise HypervisorError("invalid_target")
        roots, root_error = self._inventory_roots()
        target = self._canonical_vmx(observation.target_ref, roots)
        if root_error or target is None:
            raise HypervisorError("invalid_target")
        metadata = self._parse_vmx(target)
        expected_id = (
            metadata[1]
            if metadata and metadata[1]
            else hashlib.sha256(str(target).casefold().encode("utf-8")).hexdigest()
        )
        if observation.identity.external_id != expected_id:
            raise HypervisorError("invalid_target")
        _, executable = await self._resolved()
        command_by_action = {
            LifecycleAction.START: ["-T", "ws", "start", str(target), "gui"],
            LifecycleAction.GRACEFUL_SHUTDOWN: ["-T", "ws", "stop", str(target), "soft"],
            LifecycleAction.SUSPEND: ["-T", "ws", "suspend", str(target), "soft"],
            LifecycleAction.RESUME: ["-T", "ws", "start", str(target), "gui"],
        }
        command = command_by_action.get(action)
        if command is None:
            # Restart is a guarded composite in HypervisorService, not a direct
            # provider command. Keep an invalid direct adapter call a typed error.
            raise HypervisorError("unsupported_action")
        if before_dispatch is not None:
            before_dispatch()
        timeout_options = {"timeout_seconds": LIFECYCLE_ACTION_TIMEOUT_SECONDS}
        result = await run_in_threadpool(self.runner.run, executable, command, **timeout_options)
        if result.returncode != 0 or result.truncated:
            raise HypervisorError("provider_action_failed")

    def _inventory_roots(self) -> tuple[tuple[Path, ...], bool]:
        raw = os.getenv("CYBERLAB_VMX_ROOTS", "").strip()
        if not raw:
            return (), False
        roots: list[Path] = []
        invalid = False
        for item in raw.split(os.pathsep):
            value = item.strip().strip('"')
            if not value:
                continue
            path = Path(os.path.expandvars(value)).expanduser()
            try:
                resolved = path.resolve(strict=True)
            except OSError:
                invalid = True
                continue
            if path.is_absolute() and resolved.is_dir():
                roots.append(resolved)
            else:
                invalid = True
        return tuple(roots), invalid

    @staticmethod
    def _scan_inventory_roots(roots: tuple[Path, ...]) -> tuple[set[Path], bool]:
        found: set[Path] = set()
        inspected = 0
        deadline = time.monotonic() + MAX_SCAN_SECONDS
        for root in roots:
            for current, directories, files in os.walk(root, followlinks=False):
                directories[:] = [name for name in directories if not (Path(current) / name).is_symlink()]
                inspected += len(directories) + len(files)
                if inspected > MAX_SCAN_ENTRIES or time.monotonic() > deadline:
                    return found, False
                for name in files:
                    if name.casefold().endswith(".vmx"):
                        canonical = VMwareAdapter._canonical_vmx(str(Path(current) / name), roots)
                        if canonical is not None:
                            found.add(canonical)
                            if len(found) >= MAX_INVENTORY_ITEMS:
                                return found, False
        return found, True

    @staticmethod
    def _canonical_vmx(value: str, roots: tuple[Path, ...]) -> Path | None:
        if not value or "\x00" in value:
            return None
        candidate = Path(value)
        if not candidate.is_absolute() or candidate.suffix.casefold() != ".vmx":
            return None
        try:
            resolved = candidate.resolve(strict=True)
            if not resolved.is_file():
                return None
            if not any(resolved.is_relative_to(root) for root in roots):
                return None
            return resolved
        except (OSError, ValueError):
            return None

    @staticmethod
    def _parse_vmx(path: Path) -> tuple[str, str | None, str | None] | None:
        try:
            if path.stat().st_size > MAX_VMX_BYTES:
                return None
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        values: dict[str, str] = {}
        for line in content.splitlines():
            match = re.match(r'^\s*([A-Za-z0-9_.-]+)\s*=\s*"((?:[^"\\]|\\.)*)"\s*$', line)
            if not match:
                continue
            key, value = match.groups()
            if key.casefold() in {"displayname", "uuid.bios", "uuid.location", "checkpoint.vmstate"}:
                values.setdefault(key.casefold(), value.replace('\\"', '"').replace('\\\\', '\\'))
        name = values.get("displayname") or path.stem
        vm_uuid = values.get("uuid.bios") or values.get("uuid.location")
        if vm_uuid:
            normalized_uuid = re.sub(r"[^A-Fa-f0-9]", "", vm_uuid).casefold()
            if len(normalized_uuid) != 32:
                return None
            try:
                vm_uuid = str(UUID(normalized_uuid))
            except ValueError:
                return None
        return name[:120], vm_uuid or None, values.get("checkpoint.vmstate")

    @staticmethod
    def _state_from_vmx_evidence(
        vmx_path: Path,
        checkpoint_state: str | None,
        *,
        inventory_complete: bool,
    ) -> tuple[VMState, str]:
        """Use VMware's VMX suspend marker and lock artifacts conservatively.

        vmrun list is authoritative for running VMs, but not for stopped versus
        suspended VMs. A valid checkpoint reference plus its VMSS file confirms a
        suspended VM. A clean, complete inventory with neither lock nor suspend
        artifacts supports stopped. Any ambiguity remains unknown.
        """
        if not inventory_complete:
            return VMState.UNKNOWN, "provider-inventory-incomplete"
        try:
            vmx = vmx_path.resolve(strict=True)
            if not vmx.is_file() or vmx.suffix.casefold() != ".vmx":
                return VMState.UNKNOWN, "vmx-identity-unverified"
            vm_directory = vmx.parent.resolve(strict=True)
            entries: list[Path] = []
            for index, entry in enumerate(vm_directory.iterdir()):
                if index >= MAX_VM_DIRECTORY_STATE_ENTRIES:
                    return VMState.UNKNOWN, "vm-state-probe-incomplete"
                entries.append(entry)
        except (OSError, ValueError):
            return VMState.UNKNOWN, "vm-state-probe-inaccessible"

        if any(entry.name.casefold().endswith(".lck") for entry in entries):
            return VMState.UNKNOWN, "vmware-lock-marker-present"

        if checkpoint_state and checkpoint_state.strip():
            try:
                checkpoint = Path(checkpoint_state.strip())
                candidate = checkpoint if checkpoint.is_absolute() else vm_directory / checkpoint
                normalized_checkpoint = candidate.resolve(strict=False)
                if (
                    not normalized_checkpoint.is_relative_to(vm_directory)
                    or normalized_checkpoint.suffix.casefold() != ".vmss"
                ):
                    return VMState.UNKNOWN, "suspend-state-path-invalid"
                resolved_checkpoint = normalized_checkpoint.resolve(strict=True)
                if not resolved_checkpoint.is_file():
                    return VMState.UNKNOWN, "suspend-state-file-missing"
                return VMState.SUSPENDED, "suspend-state-file-present"
            except (OSError, ValueError):
                return VMState.UNKNOWN, "suspend-state-file-missing"

        try:
            if any(entry.is_file() and entry.suffix.casefold() == ".vmss" for entry in entries):
                return VMState.UNKNOWN, "unreferenced-suspend-state-present"
        except OSError:
            return VMState.UNKNOWN, "vm-state-probe-inaccessible"
        return VMState.STOPPED, "powered-off-no-lock-or-suspend-state"


class VirtualBoxAdapter(LocalHypervisorAdapter):
    kind = ProviderKind.VIRTUALBOX

    async def discover(self) -> ProviderSnapshot:
        observed_at = datetime.now(UTC)
        try:
            _, executable = await self._resolved()
            registered_result, running_result = await asyncio.gather(
                run_in_threadpool(self.runner.run, executable, ["list", "vms"]),
                run_in_threadpool(self.runner.run, executable, ["list", "runningvms"]),
            )
            if any(result.returncode != 0 or result.truncated for result in (registered_result, running_result)):
                return ProviderSnapshot(self.kind, True, (), observed_at, False, "provider_query_failed")
            registered = self._parse_list(registered_result.stdout)
            running = self._parse_list(running_result.stdout)
            complete = len(registered) <= MAX_INVENTORY_ITEMS and len(registered) <= MAX_VMSTATE_QUERIES
            complete = complete and self._well_formed_listing(registered_result.stdout)
            complete = complete and self._well_formed_listing(running_result.stdout)
            queryable_ids = {vm_uuid for vm_uuid, _ in registered[:MAX_VMSTATE_QUERIES]}
            semaphore = asyncio.Semaphore(VMSTATE_QUERY_CONCURRENCY)

            async def get_vm_state(vm_uuid: str) -> tuple[str, str, bool]:
                async with semaphore:
                    details = await run_in_threadpool(
                        self.runner.run, executable, ["showvminfo", vm_uuid, "--machinereadable"]
                    )
                if details.returncode != 0 or details.truncated:
                    return vm_uuid, "unknown", False
                has_state = any(line.startswith("VMState=") for line in details.stdout.splitlines())
                raw_state = self._state_from_details(details.stdout)
                return vm_uuid, raw_state, has_state

            state_results = await asyncio.gather(*(get_vm_state(vm_uuid) for vm_uuid in queryable_ids))
            states = {vm_uuid: raw_state for vm_uuid, raw_state, _ in state_results}
            query_failed = not all(success for _, _, success in state_results)
            if query_failed:
                complete = False
            observations: list[Observation] = []
            for vm_uuid, name in registered[:MAX_INVENTORY_ITEMS]:
                raw_state = states.get(vm_uuid, "unknown")
                state = normalize_state(self.kind, raw_state)
                if vm_uuid in running and state in {VMState.UNKNOWN, VMState.STOPPED}:
                    state, raw_state = VMState.RUNNING, "listed-running"
                observations.append(
                    Observation(VMIdentity(self.kind, vm_uuid), name, state, raw_state, observed_at, vm_uuid)
                )
            return ProviderSnapshot(
                self.kind,
                True,
                tuple(observations),
                observed_at,
                complete,
                "provider_query_failed" if query_failed else "partial_inventory" if not complete else None,
            )
        except HypervisorError as exc:
            return ProviderSnapshot(self.kind, False, (), observed_at, False, exc.code)

    async def execute(
        self,
        observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        vm_uuid = observation.identity.external_id
        if (
            observation.identity.provider is not self.kind
            or not re.fullmatch(r"[0-9a-fA-F-]{16,64}", vm_uuid)
            or observation.target_ref.casefold() != vm_uuid.casefold()
        ):
            raise HypervisorError("invalid_target")
        _, executable = await self._resolved()
        if action is LifecycleAction.START:
            args = ["startvm", vm_uuid, "--type", "gui"]
        elif action is LifecycleAction.GRACEFUL_SHUTDOWN:
            args = ["controlvm", vm_uuid, "acpipowerbutton"]
        elif action is LifecycleAction.SUSPEND:
            args = ["controlvm", vm_uuid, "savestate"]
        elif action is LifecycleAction.RESUME:
            if observation.state is VMState.SUSPENDED:
                # A saved VirtualBox machine is restored with startvm. The
                # controlvm resume command only applies to a paused, running VM.
                args = ["startvm", vm_uuid, "--type", "gui"]
            elif observation.state is VMState.PAUSED:
                args = ["controlvm", vm_uuid, "resume"]
            else:
                raise HypervisorError("invalid_transition")
        else:
            raise HypervisorError("unsupported_action")
        if before_dispatch is not None:
            before_dispatch()
        timeout_options = {"timeout_seconds": LIFECYCLE_ACTION_TIMEOUT_SECONDS}
        result = await run_in_threadpool(self.runner.run, executable, args, **timeout_options)
        if result.returncode != 0 or result.truncated:
            raise HypervisorError("provider_action_failed")

    @staticmethod
    def _parse_list(output: str) -> list[tuple[str, str]]:
        values: list[tuple[str, str]] = []
        for line in output.splitlines():
            match = re.fullmatch(r'\s*"((?:[^"\\]|\\.)*)"\s+\{([0-9a-fA-F-]{16,64})\}\s*', line)
            if match:
                name, vm_uuid = match.groups()
                try:
                    normalized_uuid = str(UUID(vm_uuid))
                except ValueError:
                    continue
                values.append((normalized_uuid, name.replace('\\"', '"')[:120]))
                if len(values) > MAX_INVENTORY_ITEMS:
                    break
        return values

    @staticmethod
    def _well_formed_listing(output: str) -> bool:
        return all(
            not line.strip() or bool(VirtualBoxAdapter._parse_list(line))
            for line in output.splitlines()
        )

    @staticmethod
    def _state_from_details(output: str) -> str:
        for line in output.splitlines():
            if line.startswith("VMState="):
                return line.split("=", 1)[1].strip().strip('"')
        return "unknown"


def create_adapters(
    runner: Runner | None = None,
    resolver: ExecutableResolver | None = None,
) -> dict[ProviderKind, LocalHypervisorAdapter]:
    command_runner = runner or CommandRunner()
    registry = ProviderRegistry(command_runner, resolver or ExecutableResolver())
    return {
        ProviderKind.VMWARE: VMwareAdapter(registry, command_runner),
        ProviderKind.VIRTUALBOX: VirtualBoxAdapter(registry, command_runner),
    }
