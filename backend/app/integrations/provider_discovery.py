"""Provider executable resolution and capability detection."""

from __future__ import annotations

import os
import re
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .command_runner import CommandRunner, ResolvedExecutable, Runner
from .hypervisor_contracts import Capability, HypervisorError, ProviderInfo, ProviderKind

DETECTION_TTL_SECONDS = 30.0

_REGISTRY_KEYS = {
    ProviderKind.VMWARE: (
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\vmrun.exe",
        r"SOFTWARE\VMware, Inc.\VMware Workstation",
        r"SOFTWARE\VMware, Inc.\VMware Player",
    ),
    ProviderKind.VIRTUALBOX: (
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\VBoxManage.exe",
        r"SOFTWARE\Oracle\VirtualBox",
    ),
}
_REGISTRY_INSTALL_VALUES = ("", "InstallPath", "InstallDir", "InstallLocation")


def _windows_registry_paths(provider: ProviderKind) -> tuple[Path, ...]:
    """Read known vendor/App Paths registry locations, ignoring inaccessible keys."""
    if os.name != "nt":
        return ()
    try:
        import winreg
    except ImportError:
        return ()

    hives = tuple(
        hive
        for hive in (
            getattr(winreg, "HKEY_LOCAL_MACHINE", None),
            getattr(winreg, "HKEY_CURRENT_USER", None),
        )
        if hive is not None
    )
    read = getattr(winreg, "KEY_READ", 0)
    views = (
        0,
        getattr(winreg, "KEY_WOW64_64KEY", 0),
        getattr(winreg, "KEY_WOW64_32KEY", 0),
    )
    candidates: list[Path] = []
    seen: set[str] = set()
    for hive in hives:
        for key_path in _REGISTRY_KEYS[provider]:
            for view in views:
                try:
                    key = winreg.OpenKey(hive, key_path, 0, read | view)
                except (OSError, ValueError, TypeError):
                    continue
                try:
                    for value_name in _REGISTRY_INSTALL_VALUES:
                        try:
                            value, _value_type = winreg.QueryValueEx(key, value_name)
                        except (OSError, ValueError, TypeError):
                            continue
                        if not isinstance(value, str) or not value.strip():
                            continue
                        location = Path(os.path.expandvars(value.strip().strip('"'))).expanduser()
                        normalized = os.path.normcase(str(location))
                        if normalized not in seen:
                            seen.add(normalized)
                            candidates.append(location)
                except (OSError, ValueError, TypeError):
                    continue
                finally:
                    try:
                        winreg.CloseKey(key)
                    except (OSError, ValueError, TypeError):
                        pass
    return tuple(candidates)


@dataclass(frozen=True, slots=True)
class Resolution:
    executable: ResolvedExecutable | None
    reason: str | None


class ExecutableResolver:
    """Resolve only the expected CLI name from an explicit or trusted location."""

    _CONFIG = {
        ProviderKind.VMWARE: "CYBERLAB_VMRUN",
        ProviderKind.VIRTUALBOX: "CYBERLAB_VBOXMANAGE",
    }
    _NAMES = {
        ProviderKind.VMWARE: ("vmrun.exe", "vmrun"),
        ProviderKind.VIRTUALBOX: ("VBoxManage.exe", "VBoxManage"),
    }

    def __init__(self, environ: dict[str, str] | None = None) -> None:
        self.environ = environ if environ is not None else os.environ

    def resolve(self, provider: ProviderKind) -> Resolution:
        variable = self._CONFIG[provider]
        configured = self.environ.get(variable, "").strip().strip('"')
        names = tuple(name.casefold() for name in self._NAMES[provider])
        if configured:
            try:
                path = Path(os.path.expandvars(configured)).expanduser()
            except (OSError, RuntimeError, ValueError):
                return Resolution(None, "invalid_path")
            if not path.is_absolute() or path.name.casefold() not in names:
                return Resolution(None, "invalid_path")
            executable, reason = self._validate_candidate(provider, path)
            if executable is not None:
                return Resolution(executable, None)
            return Resolution(None, reason or "invalid_path")

        for location in _windows_registry_paths(provider):
            for candidate in self._candidate_files(location, names):
                executable, _reason = self._validate_candidate(provider, candidate)
                if executable is not None:
                    return Resolution(executable, None)

        for candidate in self._standard_paths(provider):
            executable, _reason = self._validate_candidate(provider, candidate)
            if executable is not None:
                return Resolution(executable, None)

        for name in self._NAMES[provider]:
            try:
                located = shutil.which(name, path=self.environ.get("PATH"))
            except (OSError, ValueError):
                continue
            if located:
                try:
                    path = Path(located)
                except (OSError, ValueError):
                    continue
                executable, _reason = self._validate_candidate(provider, path)
                if executable is not None:
                    return Resolution(executable, None)
        return Resolution(None, "missing")

    @staticmethod
    def _candidate_files(location: Path, names: tuple[str, ...]) -> tuple[Path, ...]:
        if location.name.casefold() in names:
            return (location,)
        return tuple(location / name for name in names)

    @staticmethod
    def _validate_candidate(
        provider: ProviderKind, path: Path
    ) -> tuple[ResolvedExecutable | None, str | None]:
        if not path.is_absolute():
            return None, "invalid_path"
        try:
            if not path.is_file():
                return None, "invalid_path"
            return ResolvedExecutable(provider.value, path.resolve(strict=True)), None
        except (OSError, RuntimeError, ValueError):
            return None, "inaccessible"

    def _standard_paths(self, provider: ProviderKind) -> tuple[Path, ...]:
        if provider is ProviderKind.VIRTUALBOX:
            roots = [
                self.environ.get("ProgramW6432", r"C:\Program Files"),
                self.environ.get("ProgramFiles", r"C:\Program Files"),
                self.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            ]
            products: tuple[Path, ...] = (Path("Oracle") / "VirtualBox",)
            return tuple(
                Path(root) / product / name
                for root in dict.fromkeys(roots)
                for product in products
                for name in self._NAMES[provider]
            )
        roots = [
            self.environ.get("ProgramW6432", r"C:\Program Files"),
            self.environ.get("ProgramFiles", r"C:\Program Files"),
            self.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        ]
        products = (Path("VMware") / "VMware Workstation", Path("VMware") / "VMware Player")
        return tuple(
            Path(root) / product / name
            for root in dict.fromkeys(roots)
            for product in products
            for name in self._NAMES[provider]
        )


class ProviderRegistry:
    """Detect installed providers and cache results briefly to avoid CLI churn."""

    def __init__(
        self,
        runner: Runner | None = None,
        resolver: ExecutableResolver | None = None,
        *,
        ttl_seconds: float = DETECTION_TTL_SECONDS,
    ) -> None:
        self.runner = runner or CommandRunner(timeout_seconds=3.0)
        self.resolver = resolver or ExecutableResolver()
        self.ttl_seconds = ttl_seconds
        self._cache: dict[ProviderKind, tuple[float, ProviderInfo, ResolvedExecutable | None]] = {}
        self._lock = threading.Lock()

    def detect(self, provider: ProviderKind, *, refresh: bool = False) -> tuple[ProviderInfo, ResolvedExecutable | None]:
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(provider)
            if cached and not refresh and now < cached[0]:
                return cached[1], cached[2]

        resolution = self.resolver.resolve(provider)
        result: tuple[ProviderInfo, ResolvedExecutable | None]
        if resolution.executable is None:
            code = {
                "invalid_path": "provider_invalid",
                "inaccessible": "provider_unavailable",
            }.get(resolution.reason or "", "provider_missing")
            info = ProviderInfo(provider, False, None, frozenset(), code)
            result = (info, None)
        else:
            args = ["-T", "ws", "list"] if provider is ProviderKind.VMWARE else ["--version"]
            try:
                command = self.runner.run(resolution.executable, args)
            except HypervisorError as exc:
                code = "provider_timeout" if exc.code == "provider_timeout" else "provider_unavailable"
                result = (ProviderInfo(provider, False, None, frozenset(), code), resolution.executable)
            else:
                version_text = (command.stdout or command.stderr).strip()
                if command.returncode != 0 or not version_text or command.truncated:
                    result = (ProviderInfo(provider, False, None, frozenset(), "provider_unavailable"), resolution.executable)
                else:
                    version = "detected" if provider is ProviderKind.VMWARE else self._version(version_text)
                    if not version:
                        result = (ProviderInfo(provider, False, None, frozenset(), "provider_unsupported"), resolution.executable)
                    else:
                        capabilities = {
                            Capability.DISCOVER,
                            Capability.START,
                            Capability.GRACEFUL_SHUTDOWN,
                            Capability.SUSPEND,
                            Capability.RESUME,
                            Capability.RESTART,
                        }
                        result = (ProviderInfo(provider, True, version, frozenset(capabilities)), resolution.executable)

        with self._lock:
            self._cache[provider] = (now + self.ttl_seconds, result[0], result[1])
        return result

    @staticmethod
    def _version(output: str) -> str | None:
        match = re.search(r"(?:version\s*)?([0-9]+(?:\.[0-9]+){1,3})", output, re.IGNORECASE)
        if match:
            return match.group(1)
        if "vmrun" in output.casefold() or "virtualbox" in output.casefold():
            return "detected"
        return None
