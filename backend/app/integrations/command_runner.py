"""Bounded subprocess runner for the allowlisted local hypervisor CLIs."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, Sequence

from .hypervisor_contracts import HypervisorError

MAX_ARGUMENTS = 32
MAX_ARGUMENT_LENGTH = 4096
MAX_OUTPUT_BYTES = 128 * 1024
MAX_TIMEOUT_SECONDS = 30.0
LIFECYCLE_ACTION_TIMEOUT_SECONDS = MAX_TIMEOUT_SECONDS
GUI_START_TIMEOUT_SECONDS = LIFECYCLE_ACTION_TIMEOUT_SECONDS


@dataclass(frozen=True, slots=True)
class ResolvedExecutable:
    provider: str
    path: Path


@dataclass(frozen=True, slots=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str
    truncated: bool
    elapsed_seconds: float


class Runner(Protocol):
    def run(
        self,
        executable: ResolvedExecutable,
        arguments: Sequence[str],
        *,
        timeout_seconds: float | None = None,
    ) -> CommandResult: ...


class CommandRunner:
    """Run fixed provider commands without a shell and with bounded resources."""

    def __init__(self, *, timeout_seconds: float = 8.0, max_output_bytes: int = MAX_OUTPUT_BYTES) -> None:
        if not 0 < timeout_seconds <= MAX_TIMEOUT_SECONDS:
            raise ValueError("timeout must be between 0 and 30 seconds")
        if not 1024 <= max_output_bytes <= MAX_OUTPUT_BYTES:
            raise ValueError("output limit must be between 1 KiB and 128 KiB")
        self.timeout_seconds = timeout_seconds
        self.max_output_bytes = max_output_bytes

    def run(
        self,
        executable: ResolvedExecutable,
        arguments: Sequence[str],
        *,
        timeout_seconds: float | None = None,
    ) -> CommandResult:
        path = executable.path
        if not path.is_absolute() or not path.is_file():
            raise HypervisorError("provider_missing")
        expected = {"vmware": {"vmrun", "vmrun.exe"}, "virtualbox": {"vboxmanage", "vboxmanage.exe"}}
        if executable.provider not in expected or path.name.casefold() not in expected[executable.provider]:
            raise HypervisorError("provider_invalid")
        args = list(arguments)
        if len(args) > MAX_ARGUMENTS or any(
            not isinstance(arg, str) or "\x00" in arg or len(arg) > MAX_ARGUMENT_LENGTH for arg in args
        ):
            raise HypervisorError("invalid_command")
        command_timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        if not 0 < command_timeout <= MAX_TIMEOUT_SECONDS:
            raise ValueError("command timeout must be between 0 and 30 seconds")

        env = self._trusted_environment(path)
        stdout_chunks: list[bytes] = []
        stderr_chunks: list[bytes] = []
        bytes_by_stream = {"stdout": 0, "stderr": 0}
        exceeded = threading.Event()
        start = time.monotonic()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            process = subprocess.Popen(
                [str(path), *args],
                shell=False,
                cwd=str(path.parent),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                close_fds=True,
                creationflags=creationflags,
            )
        except FileNotFoundError as exc:
            raise HypervisorError("provider_missing") from exc
        except OSError as exc:
            raise HypervisorError("provider_unavailable") from exc

        def drain(stream, chunks: list[bytes], label: str) -> None:
            if stream is None:
                return
            while True:
                block = stream.read(4096)
                if not block:
                    return
                per_stream_limit = self.max_output_bytes // 2
                remaining = per_stream_limit - bytes_by_stream[label]
                if remaining > 0:
                    chunks.append(block[:remaining])
                    bytes_by_stream[label] += min(len(block), remaining)
                if len(block) > remaining:
                    exceeded.set()

        threads = [
            threading.Thread(target=drain, args=(process.stdout, stdout_chunks, "stdout"), daemon=True),
            threading.Thread(target=drain, args=(process.stderr, stderr_chunks, "stderr"), daemon=True),
        ]
        for thread in threads:
            thread.start()

        deadline = start + command_timeout
        timed_out = False
        while process.poll() is None:
            if exceeded.is_set():
                process.kill()
                break
            if time.monotonic() >= deadline:
                timed_out = True
                process.kill()
                break
            time.sleep(0.01)
        try:
            process.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=1.0)
        for thread in threads:
            thread.join(timeout=1.0)
        if timed_out:
            raise HypervisorError("provider_timeout")
        return CommandResult(
            returncode=int(process.returncode or 0),
            stdout=b"".join(stdout_chunks).decode("utf-8-sig", errors="replace"),
            stderr=b"".join(stderr_chunks).decode("utf-8-sig", errors="replace"),
            truncated=exceeded.is_set(),
            elapsed_seconds=max(0.0, time.monotonic() - start),
        )

    @staticmethod
    def _trusted_environment(executable: Path) -> dict[str, str]:
        result: dict[str, str] = {}
        for name in (
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "SYSTEMDRIVE",
            "COMPUTERNAME",
            "USERNAME",
            "USERDOMAIN",
        ):
            value = os.environ.get(name)
            if value:
                result[name] = value
        system_root = result.get("SYSTEMROOT") or result.get("WINDIR")
        search_path = [str(executable.parent)]
        if system_root:
            search_path.append(str(Path(system_root) / "System32"))
        result["PATH"] = os.pathsep.join(search_path)
        return result
