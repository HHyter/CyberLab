"""M04 provider, runner, state, path and lifecycle regressions."""

from __future__ import annotations

import asyncio
import io
import os
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.integrations.command_runner import (
    GUI_START_TIMEOUT_SECONDS,
    LIFECYCLE_ACTION_TIMEOUT_SECONDS,
    MAX_TIMEOUT_SECONDS,
    CommandRunner,
    ResolvedExecutable,
)
from app.integrations.hypervisor_adapters import VirtualBoxAdapter, VMwareAdapter
from app.integrations.hypervisor_contracts import (
    Capability,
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
from app.integrations.provider_discovery import ExecutableResolver, ProviderRegistry
from app.services.hypervisors import HypervisorService


class FakeRunner:
    def __init__(
        self,
        responses: dict[tuple[str, ...], tuple[int, str, str, bool]] | None = None,
        events: list[str] | None = None,
    ) -> None:
        self.responses = responses or {}
        self.calls: list[tuple[str, ...]] = []
        self.timeouts: list[float | None] = []
        self.events = events

    def run(
        self,
        executable: ResolvedExecutable,
        arguments: Sequence[str],
        *,
        timeout_seconds: float | None = None,
    ):
        if self.events is not None:
            self.events.append("runner")
        self.calls.append((executable.provider, *arguments))
        self.timeouts.append(timeout_seconds)
        return FakeResult(*self.responses.get((executable.provider, *arguments), (0, "", "", False)))


class FakeResult:
    def __init__(self, returncode: int, stdout: str = "", stderr: str = "", truncated: bool = False) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.truncated = truncated


class FakeProvider:
    kind = ProviderKind.VIRTUALBOX

    def __init__(self, state: VMState = VMState.RUNNING, *, fail: bool = False) -> None:
        self.state = state
        self.fail = fail
        self.calls: list[LifecycleAction] = []
        self.identity = VMIdentity(self.kind, "01234567-89ab-cdef-0123-456789abcdef")

    async def detect(self) -> ProviderInfo:
        return ProviderInfo(self.kind, True, "7.2.0", frozenset(Capability))

    async def discover(self) -> ProviderSnapshot:
        now = datetime.now(UTC)
        item = Observation(self.identity, "Test VM", self.state, self.state.value, now, self.identity.external_id)
        return ProviderSnapshot(self.kind, True, (item,), now, True)

    async def execute(
        self,
        observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        if before_dispatch is not None:
            before_dispatch()
        self.calls.append(action)
        if self.fail:
            raise HypervisorError("provider_action_failed")
        self.state = {
            LifecycleAction.START: VMState.RUNNING,
            LifecycleAction.GRACEFUL_SHUTDOWN: VMState.STOPPED,
            LifecycleAction.SUSPEND: VMState.SUSPENDED,
            LifecycleAction.RESUME: VMState.RUNNING,
        }[action]


def test_normalize_known_and_unknown_native_states() -> None:
    assert normalize_state(ProviderKind.VIRTUALBOX, "poweroff") is VMState.STOPPED
    assert normalize_state(ProviderKind.VIRTUALBOX, "paused") is VMState.PAUSED
    assert normalize_state(ProviderKind.VIRTUALBOX, "saved") is VMState.SUSPENDED
    assert normalize_state(ProviderKind.VMWARE, "poweredOn") is VMState.RUNNING
    assert normalize_state(ProviderKind.VIRTUALBOX, "starting") is VMState.TRANSITIONING
    assert normalize_state(ProviderKind.VIRTUALBOX, "unavailable") is VMState.UNAVAILABLE
    assert normalize_state(ProviderKind.VMWARE, "vendor-new-state") is VMState.UNKNOWN


def test_resolver_prefers_configured_path_with_spaces_and_unicode(tmp_path: Path) -> None:
    executable = tmp_path / "VM Tools Ω" / "vmrun.exe"
    executable.parent.mkdir()
    executable.touch()
    resolver = ExecutableResolver({"CYBERLAB_VMRUN": str(executable)})
    result = resolver.resolve(ProviderKind.VMWARE)
    assert result.executable is not None
    assert result.executable.path == executable.resolve()


def test_resolver_rejects_relative_or_wrong_configured_path(tmp_path: Path) -> None:
    resolver = ExecutableResolver({"CYBERLAB_VMRUN": str(tmp_path / "VBoxManage.exe")})
    assert resolver.resolve(ProviderKind.VMWARE).reason == "invalid_path"
    assert ExecutableResolver({"CYBERLAB_VMRUN": "vmrun.exe"}).resolve(ProviderKind.VMWARE).reason == "invalid_path"


def test_inaccessible_configured_executable_is_reported_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    executable = tmp_path / "vmrun.exe"
    executable.touch()

    def inaccessible(_path: Path) -> bool:
        raise PermissionError("access denied")

    monkeypatch.setattr(Path, "is_file", inaccessible)
    result = ExecutableResolver({"CYBERLAB_VMRUN": str(executable)}).resolve(ProviderKind.VMWARE)
    assert result.executable is None
    assert result.reason == "inaccessible"
    info, _ = ProviderRegistry(FakeRunner(), ExecutableResolver({"CYBERLAB_VMRUN": str(executable)})).detect(
        ProviderKind.VMWARE
    )
    assert info.available is False
    assert info.reason == "provider_unavailable"


def test_resolver_discovers_executable_from_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bin_dir = tmp_path / "nonstandard" / "tools"
    bin_dir.mkdir(parents=True)
    executable = bin_dir / "VBoxManage.exe"
    executable.touch()
    monkeypatch.setattr("app.integrations.provider_discovery._windows_registry_paths", lambda _provider: ())
    result = ExecutableResolver({"PATH": str(bin_dir)}).resolve(ProviderKind.VIRTUALBOX)
    assert result.executable is not None
    assert result.executable.path == executable.resolve()


def test_resolver_discovers_nonstandard_registry_installation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install_dir = tmp_path / "Alternate Drive" / "VMware Custom"
    install_dir.mkdir(parents=True)
    executable = install_dir / "vmrun.exe"
    executable.touch()
    monkeypatch.setattr(
        "app.integrations.provider_discovery._windows_registry_paths",
        lambda provider: (install_dir,) if provider is ProviderKind.VMWARE else (),
    )
    monkeypatch.setattr("app.integrations.provider_discovery.shutil.which", lambda _name, path=None: None)
    result = ExecutableResolver({}).resolve(ProviderKind.VMWARE)
    assert result.executable is not None
    assert result.executable.path == executable.resolve()


def test_resolver_discovers_standard_installation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "Program Files"
    install_dir = root / "Oracle" / "VirtualBox"
    install_dir.mkdir(parents=True)
    executable = install_dir / "VBoxManage.exe"
    executable.touch()
    monkeypatch.setattr("app.integrations.provider_discovery._windows_registry_paths", lambda _provider: ())
    monkeypatch.setattr("app.integrations.provider_discovery.shutil.which", lambda _name, path=None: None)
    result = ExecutableResolver({"ProgramFiles": str(root), "ProgramW6432": str(root)}).resolve(
        ProviderKind.VIRTUALBOX
    )
    assert result.executable is not None
    assert result.executable.path == executable.resolve()


def test_registry_discovery_ignores_inaccessible_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    class InaccessibleRegistry:
        HKEY_LOCAL_MACHINE = object()
        HKEY_CURRENT_USER = object()
        KEY_READ = 1
        KEY_WOW64_64KEY = 2
        KEY_WOW64_32KEY = 4

        @staticmethod
        def OpenKey(*_args):
            raise PermissionError("registry access denied")

    monkeypatch.setattr("app.integrations.provider_discovery.os.name", "nt")
    monkeypatch.setitem(sys.modules, "winreg", InaccessibleRegistry)
    from app.integrations.provider_discovery import _windows_registry_paths

    assert _windows_registry_paths(ProviderKind.VIRTUALBOX) == ()


def test_missing_provider_is_reported_without_running_a_command(monkeypatch: pytest.MonkeyPatch) -> None:
    runner = FakeRunner()
    monkeypatch.setattr("app.integrations.provider_discovery.shutil.which", lambda _name, path=None: None)
    monkeypatch.setattr("app.integrations.provider_discovery._windows_registry_paths", lambda _provider: ())
    registry = ProviderRegistry(
        runner,
        ExecutableResolver({
            "ProgramW6432": r"Z:\No provider installed",
            "ProgramFiles": r"Z:\No provider installed",
            "ProgramFiles(x86)": r"Z:\No provider installed",
        }),
    )
    info, executable = registry.detect(ProviderKind.VIRTUALBOX)
    assert info.available is False
    assert info.reason == "provider_missing"
    assert executable is None
    assert runner.calls == []


def test_provider_version_failure_is_reported_without_exposing_output(tmp_path: Path) -> None:
    executable = tmp_path / "vmrun.exe"
    executable.touch()
    runner = FakeRunner({("vmware", "-T", "ws", "list"): (9, "C:\\private\\vmware path", "secret", False)})
    info, _ = ProviderRegistry(
        runner, ExecutableResolver({"CYBERLAB_VMRUN": str(executable)})
    ).detect(ProviderKind.VMWARE)
    assert info.available is False
    assert info.reason == "provider_unavailable"
    assert "private" not in str(info)


def test_vmware_detection_uses_valid_read_only_list_command(tmp_path: Path) -> None:
    executable = tmp_path / "vmrun.exe"
    executable.touch()
    runner = FakeRunner({
        ("vmware", "-T", "ws", "list"): (0, "Total running VMs: 0\n", "", False),
    })
    info, _ = ProviderRegistry(
        runner, ExecutableResolver({"CYBERLAB_VMRUN": str(executable)})
    ).detect(ProviderKind.VMWARE)
    assert info.available is True
    assert info.version == "detected"
    assert runner.calls == [("vmware", "-T", "ws", "list")]


def test_runner_rejects_missing_executable(tmp_path: Path) -> None:
    with pytest.raises(HypervisorError, match="provider_missing"):
        CommandRunner().run(ResolvedExecutable("vmware", tmp_path / "missing" / "vmrun.exe"), ["-v"])


def test_runner_passes_required_windows_identity_and_excludes_untrusted_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SYSTEMDRIVE", "C:")
    monkeypatch.setenv("COMPUTERNAME", "CYBERLAB-HOST")
    monkeypatch.setenv("USERNAME", "operator")
    monkeypatch.setenv("USERDOMAIN", "CYBERLAB-HOST")
    monkeypatch.setenv("PYTHONPATH", "untrusted-python-path")
    monkeypatch.setenv("CYBERLAB_TEST_SECRET", "never-pass-to-provider")
    result = CommandRunner._trusted_environment(tmp_path / "vmrun.exe")
    assert result["SYSTEMDRIVE"] == "C:"
    assert result["COMPUTERNAME"] == "CYBERLAB-HOST"
    assert result["USERNAME"] == "operator"
    assert result["USERDOMAIN"] == "CYBERLAB-HOST"
    assert "untrusted-python-path" not in str(result)
    assert "CYBERLAB_TEST_SECRET" not in result
    assert result["PATH"].split(os.pathsep)[0] == str(tmp_path)


def test_registry_detects_version_and_invalidates_stale_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    executable = tmp_path / "VBoxManage.exe"
    executable.touch()
    monkeypatch.setattr(
        "app.integrations.provider_discovery.shutil.which",
        lambda _name, path=None: None,
    )
    runner = FakeRunner({("virtualbox", "--version"): (0, "7.2.0r170000", "", False)})
    registry = ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(executable)}), ttl_seconds=0)
    info, path = registry.detect(ProviderKind.VIRTUALBOX)
    assert info.available is True
    assert info.version == "7.2.0"
    assert Capability.DISCOVER in info.capabilities
    assert path is not None
    assert len(runner.calls) == 1
    registry.detect(ProviderKind.VIRTUALBOX)
    assert len(runner.calls) == 2


def test_vmware_inventory_classifies_clean_unlisted_vm_as_stopped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "VM inventory Ω"
    root.mkdir()
    vmx = root / "Machine One.vmx"
    vmx.write_text('displayName = "Lab Ω"\nuuid.bios = "AABBCCDD-1234-5678-90AB-CDEF12345678"\n', encoding="utf-8")
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    exe = tmp_path / "VMware" / "vmrun.exe"
    exe.parent.mkdir()
    exe.touch()
    responses: dict[tuple[str, ...], tuple[int, str, str, bool]] = {
        ("vmware", "-T", "ws", "list"): (0, "Total running VMs: 0\n", "", False),
    }
    runner = FakeRunner(responses)
    registry = ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)}))
    adapter = VMwareAdapter(registry, runner)
    snapshot = asyncio.run(adapter.discover())
    assert snapshot.complete
    assert len(snapshot.observations) == 1
    item = snapshot.observations[0]
    assert item.name == "Lab Ω"
    assert item.identity.external_id == "aabbccdd-1234-5678-90ab-cdef12345678"
    assert item.state is VMState.STOPPED
    assert item.raw_state == "powered-off-no-lock-or-suspend-state"
    assert str(root) not in item.identity.external_id


@pytest.mark.parametrize(
    ("vmx_state", "artifact", "expected_state", "expected_reason"),
    [
        ('checkpoint.vmState = "saved.vmss"\n', "saved.vmss", VMState.SUSPENDED, "suspend-state-file-present"),
        ('checkpoint.vmState = "saved.vmss"\n', None, VMState.UNKNOWN, "suspend-state-file-missing"),
        ("", "machine.vmx.lck", VMState.UNKNOWN, "vmware-lock-marker-present"),
        ("", "orphan.vmss", VMState.UNKNOWN, "unreferenced-suspend-state-present"),
        ('checkpoint.vmState = "..\\\\outside.vmss"\n', "outside.vmss", VMState.UNKNOWN, "suspend-state-path-invalid"),
    ],
)
def test_vmware_absent_running_vm_uses_only_validated_state_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    vmx_state: str,
    artifact: str | None,
    expected_state: VMState,
    expected_reason: str,
) -> None:
    root = tmp_path / "inventory"
    root.mkdir()
    vmx = root / "machine.vmx"
    vmx.write_text(
        'displayName = "Lab VM"\nuuid.bios = "AABBCCDD1234567890ABCDEF12345678"\n' + vmx_state,
        encoding="utf-8",
    )
    if artifact:
        artifact_path = root / artifact
        if artifact.endswith(".lck"):
            artifact_path.mkdir()
        elif artifact.startswith(".."):
            artifact_path.write_text("outside", encoding="utf-8")
        else:
            artifact_path.write_text("state", encoding="utf-8")
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    exe = tmp_path / "vmrun.exe"
    exe.touch()
    runner = FakeRunner({("vmware", "-T", "ws", "list"): (0, "Total running VMs: 0\n", "", False)})
    adapter = VMwareAdapter(ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)})), runner)

    snapshot = asyncio.run(adapter.discover())

    assert snapshot.complete is True
    assert len(snapshot.observations) == 1
    observation = snapshot.observations[0]
    assert observation.state is expected_state
    assert observation.raw_state == expected_reason


def test_vmware_running_list_is_authoritative_even_when_state_artifacts_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "inventory"
    root.mkdir()
    vmx = root / "machine.vmx"
    vmx.write_text('displayName = "Lab VM"\nuuid.bios = "AABBCCDD1234567890ABCDEF12345678"\n', encoding="utf-8")
    (root / "machine.vmx.lck").mkdir()
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    exe = tmp_path / "vmrun.exe"
    exe.touch()
    runner = FakeRunner({("vmware", "-T", "ws", "list"): (0, f"Total running VMs: 1\n{vmx}\n", "", False)})
    adapter = VMwareAdapter(ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)})), runner)

    snapshot = asyncio.run(adapter.discover())

    assert snapshot.observations[0].state is VMState.RUNNING
    assert snapshot.observations[0].raw_state == "listed-running"


def test_vmware_malformed_configured_identity_is_not_invented(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "inventory"
    root.mkdir()
    (root / "machine.vmx").write_text('uuid.bios = "not-a-valid-uuid"\n', encoding="utf-8")
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    exe = tmp_path / "vmrun.exe"
    exe.touch()
    runner = FakeRunner({("vmware", "-T", "ws", "list"): (0, "Total running VMs: 0\n", "", False)})
    adapter = VMwareAdapter(ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)})), runner)

    snapshot = asyncio.run(adapter.discover())

    assert snapshot.observations == ()
    assert snapshot.complete is False
    assert snapshot.error_code == "partial_inventory"


def test_vmware_rejects_inventory_escape_and_marks_partial_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "safe"
    root.mkdir()
    outside = tmp_path / "outside.vmx"
    outside.write_text("displayName = \"Do not discover\"\n", encoding="utf-8")
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    exe = tmp_path / "vmrun.exe"
    exe.touch()
    runner = FakeRunner({
        ("vmware", "-T", "ws", "list"): (0, f"Total running VMs: 1\n{outside}\n", "", False),
    })
    adapter = VMwareAdapter(ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)})), runner)
    snapshot = asyncio.run(adapter.discover())
    assert snapshot.observations == ()
    assert snapshot.complete is False


def test_vmware_malformed_running_list_is_reported_as_partial(tmp_path: Path) -> None:
    exe = tmp_path / "vmrun.exe"
    exe.touch()
    runner = FakeRunner({
        ("vmware", "-T", "ws", "list"): (0, "unexpected private output", "", False),
    })
    snapshot = asyncio.run(
        VMwareAdapter(
            ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(exe)})), runner
        ).discover()
    )
    assert snapshot.complete is False
    assert snapshot.error_code == "provider_malformed_output"
    assert "private" not in str(snapshot)


def test_virtualbox_inventory_reads_real_state_and_unicode_name(tmp_path: Path) -> None:
    exe = tmp_path / "VBoxManage.exe"
    exe.touch()
    vm_uuid = "01234567-89ab-cdef-0123-456789abcdef"
    runner = FakeRunner({
        ("virtualbox", "--version"): (0, "7.2.0r170000", "", False),
        ("virtualbox", "list", "vms"): (0, f'"Lab Ω" {{{vm_uuid}}}\n', "", False),
        ("virtualbox", "list", "runningvms"): (0, "", "", False),
        ("virtualbox", "showvminfo", vm_uuid, "--machinereadable"): (0, 'VMState="poweroff"\n', "", False),
    })
    adapter = VirtualBoxAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(exe)})), runner
    )
    snapshot = asyncio.run(adapter.discover())
    assert snapshot.complete
    assert len(snapshot.observations) == 1
    assert snapshot.observations[0].name == "Lab Ω"
    assert snapshot.observations[0].state is VMState.STOPPED


def test_virtualbox_malformed_listing_is_not_invented_as_inventory(tmp_path: Path) -> None:
    exe = tmp_path / "VBoxManage.exe"
    exe.touch()
    runner = FakeRunner({
        ("virtualbox", "--version"): (0, "VirtualBox 7.2.0", "", False),
        ("virtualbox", "list", "vms"): (0, 'not a VM {uuid}\n"x" {not-a-uuid}\n', "", False),
        ("virtualbox", "list", "runningvms"): (0, "", "", False),
    })
    adapter = VirtualBoxAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(exe)})), runner
    )
    snapshot = asyncio.run(adapter.discover())
    assert snapshot.observations == ()
    assert snapshot.complete is False


@pytest.mark.parametrize(
    ("details_result", "expected_complete", "expected_state"),
    [
        ((1, "", "locked", False), False, VMState.UNKNOWN),
        ((0, 'VMState="locked"\n', "", False), True, VMState.UNKNOWN),
        ((0, 'VMState="paused"\n', "", False), True, VMState.PAUSED),
    ],
)
def test_virtualbox_locked_and_inaccessible_states_are_conservative(
    tmp_path: Path, details_result, expected_complete: bool, expected_state: VMState
) -> None:
    exe = tmp_path / "VBoxManage.exe"
    exe.touch()
    vm_uuid = "01234567-89ab-cdef-0123-456789abcdef"
    runner = FakeRunner({
        ("virtualbox", "--version"): (0, "VirtualBox 7.2.0", "", False),
        ("virtualbox", "list", "vms"): (0, f'"Lab VM" {{{vm_uuid}}}\n', "", False),
        ("virtualbox", "list", "runningvms"): (0, "", "", False),
        ("virtualbox", "showvminfo", vm_uuid, "--machinereadable"): details_result,
    })
    snapshot = asyncio.run(
        VirtualBoxAdapter(
            ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(exe)})), runner
        ).discover()
    )
    assert snapshot.complete is expected_complete
    assert snapshot.observations[0].state is expected_state


def test_provider_discovery_preserves_partial_results_and_deduplicates() -> None:
    now = datetime.now(UTC)
    identity = VMIdentity(ProviderKind.VIRTUALBOX, "01234567-89ab-cdef-0123-456789abcdef")
    item = Observation(identity, "Lab VM", VMState.STOPPED, "poweroff", now, identity.external_id)

    class PartialProvider(FakeProvider):
        async def discover(self):
            return ProviderSnapshot(self.kind, True, (item, item), now, True)

    class FailedProvider(FakeProvider):
        kind = ProviderKind.VMWARE

        async def detect(self):
            return ProviderInfo(self.kind, True, "1.0", frozenset({Capability.DISCOVER}))

        async def discover(self):
            raise RuntimeError("private path must not escape")

    service = HypervisorService({
        ProviderKind.VIRTUALBOX: PartialProvider(),
        ProviderKind.VMWARE: FailedProvider(),
    })
    result = asyncio.run(service.discover())
    assert result.complete is False
    assert len(result.observations) == 1
    assert next(item for item in result.providers if item.provider is ProviderKind.VMWARE).reason == "provider_query_failed"


def test_empty_provider_inventory_is_a_complete_empty_result() -> None:
    class EmptyProvider(FakeProvider):
        async def discover(self):
            now = datetime.now(UTC)
            return ProviderSnapshot(self.kind, True, (), now, True)

    class EmptyVMwareProvider(EmptyProvider):
        kind = ProviderKind.VMWARE

    service = HypervisorService({
        ProviderKind.VIRTUALBOX: EmptyProvider(),
        ProviderKind.VMWARE: EmptyVMwareProvider(),
    })
    result = asyncio.run(service.discover())
    assert result.complete
    assert result.observations == ()


def test_concurrent_duplicate_lifecycle_requests_issue_one_provider_action() -> None:
    provider = FakeProvider()
    service = HypervisorService({provider.kind: provider})

    async def run_requests():
        return await asyncio.gather(
            service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN),
            service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN),
            return_exceptions=True,
        )

    results = asyncio.run(run_requests())
    assert sum(not isinstance(result, Exception) for result in results) == 1
    assert sum(isinstance(result, HypervisorError) for result in results) == 1
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]


def test_lifecycle_reports_accepted_when_state_verification_does_not_converge() -> None:
    provider = FakeProvider()

    async def accepted_without_state_change(
        _observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        if before_dispatch is not None:
            before_dispatch()
        provider.calls.append(action)

    provider.execute = accepted_without_state_change  # type: ignore[assignment]
    service = HypervisorService({provider.kind: provider})
    result = asyncio.run(service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    assert result.accepted is True
    assert result.completed is False
    assert result.error_code == "state_verification_pending"
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]


def test_vmware_and_virtualbox_build_fixed_lifecycle_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "inventory"
    root.mkdir()
    vmx = root / "VM Ω; safe.vmx"
    vmx.write_text('displayName = "Lab VM"\nuuid.bios = "AABBCCDD1234567890ABCDEF12345678"\n', encoding="utf-8")
    monkeypatch.setenv("CYBERLAB_VMX_ROOTS", str(root))
    vmrun = tmp_path / "vmrun.exe"
    vbox = tmp_path / "VBoxManage.exe"
    vmrun.touch()
    vbox.touch()
    dispatch_events: list[str] = []
    runner = FakeRunner({
        ("vmware", "-T", "ws", "list"): (0, "Total running VMs: 0\n", "", False),
        ("virtualbox", "--version"): (0, "VirtualBox 7.2.0", "", False),
        ("vmware", "-T", "ws", "start", str(vmx), "gui"): (0, "", "", False),
        ("vmware", "-T", "ws", "stop", str(vmx), "soft"): (0, "", "", False),
        ("vmware", "-T", "ws", "suspend", str(vmx), "soft"): (0, "", "", False),
        ("virtualbox", "startvm", "01234567-89ab-cdef-0123-456789abcdef", "--type", "gui"): (0, "", "", False),
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "acpipowerbutton"): (0, "", "", False),
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "savestate"): (0, "", "", False),
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "resume"): (0, "", "", False),
    }, events=dispatch_events)
    vmware = VMwareAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VMRUN": str(vmrun)})), runner
    )
    vbox_adapter = VirtualBoxAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(vbox)})), runner
    )
    vm_observation = Observation(
        VMIdentity(ProviderKind.VMWARE, "aabbccdd-1234-5678-90ab-cdef12345678"),
        "Lab",
        VMState.RUNNING,
        "running",
        datetime.now(UTC),
        str(vmx),
    )
    vbox_observation = Observation(
        VMIdentity(ProviderKind.VIRTUALBOX, "01234567-89ab-cdef-0123-456789abcdef"),
        "Lab",
        VMState.RUNNING,
        "running",
        datetime.now(UTC),
        "01234567-89ab-cdef-0123-456789abcdef",
    )
    for action in (
        LifecycleAction.START,
        LifecycleAction.GRACEFUL_SHUTDOWN,
        LifecycleAction.SUSPEND,
        LifecycleAction.RESUME,
    ):
        asyncio.run(
            vmware.execute(
                vm_observation,
                action,
                before_dispatch=lambda: dispatch_events.append("authorization"),
            )
        )
        assert dispatch_events[-2:] == ["authorization", "runner"]
        vbox_action_observation = vbox_observation
        if action is LifecycleAction.RESUME:
            vbox_action_observation = Observation(
                vbox_observation.identity,
                vbox_observation.name,
                VMState.PAUSED,
                "paused",
                vbox_observation.observed_at,
                vbox_observation.target_ref,
            )
        asyncio.run(
            vbox_adapter.execute(
                vbox_action_observation,
                action,
                before_dispatch=lambda: dispatch_events.append("authorization"),
            )
        )
        assert dispatch_events[-2:] == ["authorization", "runner"]
    assert ("vmware", "-T", "ws", "start", str(vmx), "gui") in runner.calls
    assert ("vmware", "-T", "ws", "stop", str(vmx), "soft") in runner.calls
    assert ("vmware", "-T", "ws", "suspend", str(vmx), "soft") in runner.calls
    assert (
        "virtualbox", "startvm", "01234567-89ab-cdef-0123-456789abcdef", "--type", "gui"
    ) in runner.calls
    vmware_start_index = runner.calls.index(("vmware", "-T", "ws", "start", str(vmx), "gui"))
    vbox_start_index = runner.calls.index(
        ("virtualbox", "startvm", "01234567-89ab-cdef-0123-456789abcdef", "--type", "gui")
    )
    assert runner.timeouts[vmware_start_index] == GUI_START_TIMEOUT_SECONDS
    assert runner.timeouts[vbox_start_index] == GUI_START_TIMEOUT_SECONDS
    assert (
        "virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "acpipowerbutton"
    ) in runner.calls
    assert ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "savestate") in runner.calls
    assert ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "resume") in runner.calls
    vmware_lifecycle_commands = (
        ("vmware", "-T", "ws", "stop", str(vmx), "soft"),
        ("vmware", "-T", "ws", "suspend", str(vmx), "soft"),
    )
    vbox_lifecycle_commands = (
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "acpipowerbutton"),
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "savestate"),
        ("virtualbox", "controlvm", "01234567-89ab-cdef-0123-456789abcdef", "resume"),
    )
    for command in vmware_lifecycle_commands + vbox_lifecycle_commands:
        command_index = runner.calls.index(command)
        assert runner.timeouts[command_index] == LIFECYCLE_ACTION_TIMEOUT_SECONDS


def test_virtualbox_resume_of_saved_vm_uses_startvm(tmp_path: Path) -> None:
    exe = tmp_path / "VBoxManage.exe"
    exe.touch()
    vm_uuid = "01234567-89ab-cdef-0123-456789abcdef"
    runner = FakeRunner({
        ("virtualbox", "--version"): (0, "7.2.0r170000", "", False),
        ("virtualbox", "startvm", vm_uuid, "--type", "gui"): (0, "", "", False),
    })
    adapter = VirtualBoxAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(exe)})), runner
    )
    saved_vm = Observation(
        VMIdentity(ProviderKind.VIRTUALBOX, vm_uuid),
        "Saved Kali",
        VMState.SUSPENDED,
        "saved",
        datetime.now(UTC),
        vm_uuid,
    )

    asyncio.run(adapter.execute(saved_vm, LifecycleAction.RESUME))

    assert ("virtualbox", "startvm", vm_uuid, "--type", "gui") in runner.calls
    assert ("virtualbox", "controlvm", vm_uuid, "resume") not in runner.calls


def test_virtualbox_resume_of_paused_vm_uses_controlvm_resume(tmp_path: Path) -> None:
    exe = tmp_path / "VBoxManage.exe"
    exe.touch()
    vm_uuid = "01234567-89ab-cdef-0123-456789abcdef"
    runner = FakeRunner({
        ("virtualbox", "--version"): (0, "7.2.0r170000", "", False),
        ("virtualbox", "controlvm", vm_uuid, "resume"): (0, "", "", False),
    })
    adapter = VirtualBoxAdapter(
        ProviderRegistry(runner, ExecutableResolver({"CYBERLAB_VBOXMANAGE": str(exe)})), runner
    )
    paused_vm = Observation(
        VMIdentity(ProviderKind.VIRTUALBOX, vm_uuid),
        "Paused Kali",
        VMState.PAUSED,
        "paused",
        datetime.now(UTC),
        vm_uuid,
    )

    asyncio.run(adapter.execute(paused_vm, LifecycleAction.RESUME))

    assert ("virtualbox", "controlvm", vm_uuid, "resume") in runner.calls
    assert ("virtualbox", "startvm", vm_uuid, "--type", "gui") not in runner.calls


def test_service_serializes_valid_action_and_rejects_duplicate_transition() -> None:
    provider = FakeProvider()
    service = HypervisorService({provider.kind: provider})
    result = asyncio.run(service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    assert result.accepted and result.completed and result.state is VMState.STOPPED
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]
    with pytest.raises(HypervisorError, match="invalid_transition"):
        asyncio.run(service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]


def test_service_never_retries_uncertain_provider_action() -> None:
    provider = FakeProvider(fail=True)
    service = HypervisorService({provider.kind: provider})
    with pytest.raises(HypervisorError, match="provider_action_failed"):
        asyncio.run(service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]


def test_service_rejects_missing_capability_before_provider_action() -> None:
    provider = FakeProvider()

    async def detect_without_shutdown_capability():
        return ProviderInfo(provider.kind, True, "7.2.0", frozenset({Capability.DISCOVER}))

    provider.detect = detect_without_shutdown_capability  # type: ignore[method-assign]
    service = HypervisorService({provider.kind: provider})
    with pytest.raises(HypervisorError, match="unsupported_action"):
        asyncio.run(service.perform(provider.identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    assert provider.calls == []


def test_service_rejects_option_like_uninventoried_target_and_unknown_action() -> None:
    provider = FakeProvider()
    service = HypervisorService({provider.kind: provider})
    arbitrary_identity = VMIdentity(provider.kind, "--controlvm")
    with pytest.raises(HypervisorError, match="target_not_found"):
        asyncio.run(service.perform(arbitrary_identity, LifecycleAction.GRACEFUL_SHUTDOWN))
    with pytest.raises(HypervisorError, match="unsupported_action"):
        asyncio.run(service.perform(provider.identity, "poweroff"))  # type: ignore[arg-type]
    assert provider.calls == []


def test_command_runner_uses_shell_false_and_limits_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    executable = tmp_path / "vmrun.exe"
    executable.touch()
    captured: dict[str, object] = {}

    class Process:
        def __init__(self, args, **kwargs) -> None:
            captured["args"] = args
            captured.update(kwargs)
            self.stdout = io.BytesIO(b"x" * 2048)
            self.stderr = io.BytesIO(b"")
            self.returncode: int | None = None

        def poll(self):
            return self.returncode

        def kill(self):
            self.returncode = -9

        def wait(self, timeout=None):
            self.returncode = self.returncode or 0
            return self.returncode

    monkeypatch.setattr("app.integrations.command_runner.subprocess.Popen", Process)
    runner = CommandRunner(timeout_seconds=1, max_output_bytes=1024)
    result = runner.run(
        ResolvedExecutable("vmware", executable),
        ["-T", "ws", "list", "VM Ω with spaces.vmx; harmless"],
    )
    assert captured["shell"] is False
    assert captured["args"] == [
        str(executable), "-T", "ws", "list", "VM Ω with spaces.vmx; harmless"
    ]
    assert result.truncated
    assert len(result.stdout.encode("utf-8")) <= 512


def test_command_runner_bounds_timeout_and_rejects_nul(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    executable = tmp_path / "vmrun.exe"
    executable.touch()

    class HangingProcess:
        def __init__(self, *_args, **_kwargs) -> None:
            self.stdout = io.BytesIO()
            self.stderr = io.BytesIO()
            self.returncode: int | None = None
            self.killed = False

        def poll(self):
            return self.returncode

        def kill(self):
            self.killed = True
            self.returncode = -9

        def wait(self, timeout=None):
            self.returncode = self.returncode or 0
            return self.returncode

    process: HangingProcess | None = None

    def create_process(*args, **kwargs):
        nonlocal process
        process = HangingProcess(*args, **kwargs)
        return process

    monkeypatch.setattr("app.integrations.command_runner.subprocess.Popen", create_process)
    runner = CommandRunner(timeout_seconds=0.03)
    with pytest.raises(HypervisorError, match="invalid_command"):
        runner.run(ResolvedExecutable("vmware", executable), ["bad\x00arg"])
    with pytest.raises(HypervisorError, match="provider_timeout"):
        runner.run(ResolvedExecutable("vmware", executable), ["-T", "ws", "list"])
    assert process is not None and process.killed


def test_command_runner_accepts_only_bounded_per_command_timeout(tmp_path: Path) -> None:
    executable = tmp_path / "VBoxManage.exe"
    executable.touch()
    runner = CommandRunner()
    with pytest.raises(ValueError, match="command timeout"):
        runner.run(
            ResolvedExecutable("virtualbox", executable),
            ["startvm", "01234567-89ab-cdef-0123-456789abcdef", "--type", "gui"],
            timeout_seconds=MAX_TIMEOUT_SECONDS + 1,
        )


def test_lifecycle_timeout_is_bounded_but_allows_graceful_vm_shutdown() -> None:
    assert MAX_TIMEOUT_SECONDS == 120.0
    assert LIFECYCLE_ACTION_TIMEOUT_SECONDS == 90.0
    assert GUI_START_TIMEOUT_SECONDS == LIFECYCLE_ACTION_TIMEOUT_SECONDS


def test_command_runner_honors_per_command_timeout_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    executable = tmp_path / "VBoxManage.exe"
    executable.touch()

    class DelayedProcess:
        def __init__(self, *_args, **_kwargs) -> None:
            self.stdout = io.BytesIO()
            self.stderr = io.BytesIO()
            self.returncode: int | None = None
            self.started = time.monotonic()
            self.killed = False

        def poll(self):
            if time.monotonic() - self.started >= 0.1:
                self.returncode = 0
            return self.returncode

        def kill(self):
            self.killed = True
            self.returncode = -9

        def wait(self, timeout=None):
            return self.returncode or 0

    monkeypatch.setattr("app.integrations.command_runner.subprocess.Popen", DelayedProcess)
    runner = CommandRunner(timeout_seconds=0.02)
    result = runner.run(
        ResolvedExecutable("virtualbox", executable),
        ["startvm", "01234567-89ab-cdef-0123-456789abcdef", "--type", "gui"],
        timeout_seconds=0.5,
    )
    assert result.returncode == 0
    assert result.elapsed_seconds >= 0.1


def test_legacy_vm_view_does_not_infer_vmware_stopped_state() -> None:
    from app.integrations.hypervisors import list_vms

    row = {"hypervisor": "VMware", "ref": "path", "state": "unknown"}
    result = list_vms([row])
    assert result == [row]
    assert result[0]["state"] == "unknown"
