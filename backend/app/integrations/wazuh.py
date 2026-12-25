"""Strict, read-only Wazuh 4.14 manager API and alerts.json adapters."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import ssl
import stat
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx
import paramiko

MANAGER_API_LIMIT = 500
MAX_AGENT_API_PAGES = 20
MAX_AGENT_COUNT = MANAGER_API_LIMIT * MAX_AGENT_API_PAGES
MAX_ALERT_BYTES_PER_READ = 1024 * 1024
MAX_ALERT_LINE_BYTES = 64 * 1024
MAX_ROTATED_FILES_TO_SCAN = 128
MISSING_ALERT_SOURCE_GENERATION = "sftp-v3:source-not-created"
_MISSING_ALERT_SOURCE_GENERATION = MISSING_ALERT_SOURCE_GENERATION
_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_SSH_USER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,31}$")
_DNS_RE = re.compile(r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*$")


class WazuhConfigurationError(ValueError):
    """Raised for incomplete or unsafe local Wazuh settings."""


class WazuhSourceError(RuntimeError):
    """Raised for bounded, user-safe source failures."""


@dataclass(frozen=True, slots=True)
class WazuhSettings:
    manager_key: str
    version_line: str
    api_url: str | None
    api_username: str | None
    api_password: str | None
    api_ca_bundle: Path | None
    ssh_host: str | None
    ssh_port: int
    ssh_username: str | None
    ssh_key_file: Path | None
    ssh_known_hosts: Path | None
    alerts_file: str
    status: str
    error_code: str | None

    @classmethod
    def from_env(cls) -> "WazuhSettings":
        manager_key = os.environ.get("WAZUH_MANAGER_KEY", "local-manager").strip()
        if not _KEY_RE.fullmatch(manager_key):
            raise WazuhConfigurationError("WAZUH_MANAGER_KEY is invalid.")
        version_line = os.environ.get("WAZUH_VERSION_LINE", "4.14").strip()
        if version_line != "4.14":
            raise WazuhConfigurationError("Only the Wazuh 4.14 source contract is supported by this collector.")

        api_url = os.environ.get("WAZUH_API_URL", "").strip() or None
        api_username = os.environ.get("WAZUH_API_USER", "").strip() or None
        api_password = os.environ.get("WAZUH_API_PASSWORD", "") or None
        api_ca_bundle = _optional_path("WAZUH_API_CA_BUNDLE")
        ssh_host = os.environ.get("WAZUH_SSH_HOST", "").strip() or None
        ssh_username = os.environ.get("WAZUH_SSH_USER", "").strip() or None
        ssh_key_file = _optional_path("WAZUH_SSH_KEY_FILE")
        ssh_known_hosts = _optional_path("WAZUH_SSH_KNOWN_HOSTS")
        alerts_file = os.environ.get("WAZUH_ALERTS_FILE", "/var/ossec/logs/alerts/alerts.json").strip()

        values = (api_url, api_username, api_password, str(api_ca_bundle) if api_ca_bundle else None,
                  ssh_host, ssh_username, str(ssh_key_file) if ssh_key_file else None,
                  str(ssh_known_hosts) if ssh_known_hosts else None)
        if not any(values):
            return cls(
                manager_key, version_line, None, None, None, None, None, 22, None, None, None,
                alerts_file, "not_configured", None,
            )
        if not all(values):
            return cls(
                manager_key, version_line, api_url, api_username, api_password, api_ca_bundle, ssh_host,
                _ssh_port(), ssh_username, ssh_key_file, ssh_known_hosts, alerts_file,
                "degraded", "incomplete_configuration",
            )

        _validate_api_url(api_url or "")
        if not _SSH_USER_RE.fullmatch(ssh_username or ""):
            raise WazuhConfigurationError("WAZUH_SSH_USER is invalid.")
        if not _valid_host(ssh_host or ""):
            raise WazuhConfigurationError("WAZUH_SSH_HOST must be an IP address or DNS name.")
        if not _valid_alert_path(alerts_file):
            raise WazuhConfigurationError("WAZUH_ALERTS_FILE must be the Wazuh 4.x alerts.json path.")
        return cls(
            manager_key, version_line, api_url, api_username, api_password, api_ca_bundle, ssh_host,
            _ssh_port(), ssh_username, ssh_key_file, ssh_known_hosts, alerts_file,
            "configured_unverified", None,
        )


def _optional_path(name: str) -> Path | None:
    value = os.environ.get(name, "").strip()
    return Path(value).expanduser() if value else None


def _ssh_port() -> int:
    raw = os.environ.get("WAZUH_SSH_PORT", "22").strip()
    try:
        port = int(raw)
    except ValueError as exc:
        raise WazuhConfigurationError("WAZUH_SSH_PORT must be an integer from 1 to 65535.") from exc
    if not 1 <= port <= 65535:
        raise WazuhConfigurationError("WAZUH_SSH_PORT must be an integer from 1 to 65535.")
    return port


def _valid_host(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return bool(_DNS_RE.fullmatch(value))


def _validate_api_url(value: str) -> None:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise WazuhConfigurationError("WAZUH_API_URL must be an HTTPS origin without credentials or query parameters.")
    if parsed.path not in ("", "/"):
        raise WazuhConfigurationError("WAZUH_API_URL must contain only an origin.")


def _valid_alert_path(value: str) -> bool:
    path = PurePosixPath(value)
    return (
        path.is_absolute()
        and ".." not in path.parts
        and path.name == "alerts.json"
        and path.parent == PurePosixPath("/var/ossec/logs/alerts")
    )


@dataclass(frozen=True, slots=True)
class AgentObservation:
    external_id: str
    name: str
    status: str
    last_seen_at: datetime | None
    manager_version: str | None


class ReadOnlyAgentProvider(Protocol):
    def list_agents(self) -> list[AgentObservation]: ...


class WazuhManagerAPI:
    """Read-only Wazuh agent status client with verified HTTPS and bounded responses."""

    def __init__(self, settings: WazuhSettings) -> None:
        if settings.status != "configured_unverified" or not settings.api_url:
            raise WazuhConfigurationError("Wazuh Manager API is not configured.")
        if not settings.api_ca_bundle or not settings.api_ca_bundle.is_file():
            raise WazuhConfigurationError("The Wazuh API CA bundle is unavailable.")
        if not settings.api_username or not settings.api_password:
            raise WazuhConfigurationError("Read-only Wazuh API credentials are incomplete.")
        self.settings = settings

    def list_agents(self) -> list[AgentObservation]:
        assert self.settings.api_url and self.settings.api_ca_bundle
        assert self.settings.api_username and self.settings.api_password
        try:
            tls_context = ssl.create_default_context(cafile=str(self.settings.api_ca_bundle))
            tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
            with httpx.Client(
                base_url=self.settings.api_url,
                verify=tls_context,
                timeout=httpx.Timeout(5.0, connect=3.0),
                follow_redirects=False,
                limits=httpx.Limits(max_connections=2, max_keepalive_connections=1),
            ) as client:
                auth = client.post(
                    "/security/user/authenticate",
                    auth=(self.settings.api_username, self.settings.api_password),
                )
                auth.raise_for_status()
                token = _extract_api_token(auth.json())
                manager_info = client.get("/manager/info", headers={"Authorization": f"Bearer {token}"})
                manager_info.raise_for_status()
                if len(manager_info.content) > 256 * 1024:
                    raise WazuhSourceError("Wazuh manager metadata exceeded the configured bound.")
                manager_version = _extract_manager_version(manager_info.json())
                if not manager_version.removeprefix("v").startswith(f"{self.settings.version_line}."):
                    raise WazuhSourceError("The configured Wazuh source version is not supported.")
                agent_headers = {"Authorization": f"Bearer {token}"}
                observations: list[AgentObservation] = []
                expected_total: int | None = None
                seen_ids: set[str] = set()
                offset = 0
                for _ in range(MAX_AGENT_API_PAGES):
                    response = client.get(
                        "/agents",
                        params={
                            "limit": MANAGER_API_LIMIT,
                            "offset": offset,
                            "select": "id,name,status,lastKeepAlive,version",
                        },
                        headers=agent_headers,
                    )
                    response.raise_for_status()
                    if len(response.content) > 2 * 1024 * 1024:
                        raise WazuhSourceError("Wazuh agent response exceeded the configured bound.")
                    payload = response.json()
                    data = payload.get("data", {}) if isinstance(payload, dict) else {}
                    items = data.get("affected_items") if isinstance(data, dict) else None
                    total_value = data.get("total_affected_items") if isinstance(data, dict) else None
                    if type(total_value) is not int or not 0 <= total_value <= MAX_AGENT_COUNT:
                        raise WazuhSourceError("Wazuh agent count exceeded the configured bound.")
                    if expected_total is None:
                        expected_total = total_value
                    elif total_value != expected_total:
                        raise WazuhSourceError("Wazuh agent inventory changed during pagination.")
                    if not isinstance(items, list) or len(items) > MANAGER_API_LIMIT:
                        raise WazuhSourceError("Wazuh agent response exceeded the configured bound.")
                    if not items and offset < total_value:
                        raise WazuhSourceError("Wazuh agent pagination returned an incomplete page.")
                    for item in items:
                        if not isinstance(item, dict):
                            raise WazuhSourceError("Wazuh agent inventory contained an invalid record.")
                        external_id = str(item.get("id", "")).strip()
                        if not external_id or len(external_id) > 64 or external_id in seen_ids:
                            raise WazuhSourceError("Wazuh agent inventory contained an invalid or duplicate ID.")
                        seen_ids.add(external_id)
                        status_value = str(item.get("status", "unknown")).casefold()
                        status = status_value if status_value in {"active", "disconnected", "pending", "never_connected"} else "unknown"
                        name = str(item.get("name", "")).strip()[:253] or f"Agent {external_id}"
                        version = str(item.get("version", "")).strip()[:40] or None
                        observations.append(
                            AgentObservation(external_id, name, status, _parse_timestamp(item.get("lastKeepAlive")), version)
                        )
                    offset += len(items)
                    if offset >= total_value:
                        break
                    if len(items) < MANAGER_API_LIMIT:
                        raise WazuhSourceError("Wazuh agent pagination returned an incomplete page.")
                else:
                    if expected_total is not None and offset < expected_total:
                        raise WazuhSourceError("Wazuh agent inventory exceeded the configured page bound.")
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise WazuhSourceError("Wazuh agent status lookup failed.") from exc
        return observations


def _extract_api_token(payload: Any) -> str:
    token = payload.get("data", {}).get("token") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token or len(token) > 8192:
        raise WazuhSourceError("Wazuh Manager API returned an invalid access token.")
    return token


def _extract_manager_version(payload: Any) -> str:
    items = payload.get("data", {}).get("affected_items") if isinstance(payload, dict) else None
    version = items[0].get("version") if isinstance(items, list) and items and isinstance(items[0], dict) else None
    if not isinstance(version, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
        raise WazuhSourceError("Wazuh Manager did not report a valid semantic version.")
    return version.removeprefix("v")


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip() or value.casefold() in {"never", "n/a", "unknown"}:
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        # Wazuh's manager pseudo-agent (ID 000) reports year 9999 as a
        # never-seen sentinel. Python/PostgreSQL drivers cannot safely round
        # trip that value as an ordinary observation; preserve it as unknown.
        if parsed.year >= 9999:
            return None
        return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
    except (OverflowError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class SourceRead:
    data: bytes
    source_generation: str
    start_offset: int
    file_size: int
    gap_detected: bool = False
    finalized: bool = False
    initial_history_skipped: bool = False


class ReadOnlyAlertSource(Protocol):
    def read(self, source_generation: str | None, byte_offset: int) -> SourceRead: ...


class WazuhSFTPAlertSource:
    """Read-only, host-key-pinned SFTP reader for the legacy Wazuh alerts.json stream."""

    def __init__(self, settings: WazuhSettings) -> None:
        if settings.status != "configured_unverified":
            raise WazuhConfigurationError("Wazuh alert source is not configured.")
        if not settings.ssh_host or not settings.ssh_username or not settings.ssh_key_file or not settings.ssh_known_hosts:
            raise WazuhConfigurationError("Wazuh SFTP settings are incomplete.")
        if not settings.ssh_key_file.is_file() or not settings.ssh_known_hosts.is_file():
            raise WazuhConfigurationError("The SSH private key or known-hosts file is unavailable.")
        if not _valid_alert_path(settings.alerts_file):
            raise WazuhConfigurationError("The configured alerts file path is not approved.")
        self.settings = settings
        self._lock = threading.RLock()
        self._client: paramiko.SSHClient | None = None
        self._sftp: paramiko.SFTPClient | None = None

    def read(self, source_generation: str | None, byte_offset: int) -> SourceRead:
        if byte_offset < 0:
            raise ValueError("byte_offset must be nonnegative")
        with self._lock:
            try:
                return self._read_from_sftp(self._get_sftp(), source_generation, byte_offset)
            except (OSError, paramiko.SSHException, EOFError) as exc:
                self._discard_connection()
                raise WazuhSourceError("Wazuh read-only SFTP connection failed.") from exc

    def close(self) -> None:
        """Close the reusable read-only SSH/SFTP session."""
        with self._lock:
            self._discard_connection()

    def _get_sftp(self) -> paramiko.SFTPClient:
        if self._client is not None and self._sftp is not None:
            return self._sftp

        settings = self.settings
        assert settings.ssh_host and settings.ssh_username and settings.ssh_key_file and settings.ssh_known_hosts
        client = paramiko.SSHClient()
        try:
            client.load_host_keys(str(settings.ssh_known_hosts))
            client.set_missing_host_key_policy(paramiko.RejectPolicy())
            client.connect(
                hostname=settings.ssh_host,
                port=settings.ssh_port,
                username=settings.ssh_username,
                key_filename=str(settings.ssh_key_file),
                allow_agent=False,
                look_for_keys=False,
                timeout=4.0,
                banner_timeout=4.0,
                auth_timeout=4.0,
            )
            sftp = client.open_sftp()
        except (OSError, paramiko.SSHException, EOFError):
            client.close()
            raise
        self._client = client
        self._sftp = sftp
        return sftp

    def _discard_connection(self) -> None:
        sftp, self._sftp = self._sftp, None
        client, self._client = self._client, None
        if sftp is not None:
            try:
                sftp.close()
            except (OSError, paramiko.SSHException):
                pass
        if client is not None:
            try:
                client.close()
            except (OSError, paramiko.SSHException):
                pass

    def _read_from_sftp(
        self,
        sftp: paramiko.SFTPClient,
        source_generation: str | None,
        byte_offset: int,
    ) -> SourceRead:
        settings = self.settings
        try:
            current_attr = _regular_file(sftp.lstat(settings.alerts_file))
        except FileNotFoundError:
            if source_generation in {None, _MISSING_ALERT_SOURCE_GENERATION}:
                # Wazuh may not create alerts.json until the first alert.
                # Keep an empty checkpoint until it exists so the first
                # event is not mistaken for history and silently skipped.
                return SourceRead(
                    b"", _MISSING_ALERT_SOURCE_GENERATION, 0, 0,
                    initial_history_skipped=False,
                )
            raise
        current_generation = _file_generation(sftp, settings.alerts_file, current_attr)
        if source_generation is None:
            confirmed_attr = _regular_file(sftp.lstat(settings.alerts_file))
            if (
                confirmed_attr.st_size != current_attr.st_size
                or (
                    current_attr.st_mtime is not None
                    and confirmed_attr.st_mtime is not None
                    and confirmed_attr.st_mtime != current_attr.st_mtime
                )
                or _file_generation(sftp, settings.alerts_file, confirmed_attr) != current_generation
            ):
                raise WazuhSourceError("The Wazuh alert source changed during initial cursor inspection.")
            return SourceRead(
                b"", current_generation, confirmed_attr.st_size, confirmed_attr.st_size,
                initial_history_skipped=confirmed_attr.st_size > 0,
            )

        selected_path = settings.alerts_file
        selected_attr = current_attr
        selected_is_rotated = False
        gap = False
        if source_generation == _MISSING_ALERT_SOURCE_GENERATION:
            # Start at byte zero when the file is first created after
            # the Collector recorded that the source did not exist.
            byte_offset = 0
        elif source_generation == "sftp-v3:pending-first-line" and byte_offset == 0:
            # Likewise, an existing empty file can acquire its first
            # complete alert without a source gap.
            byte_offset = 0
        elif source_generation != current_generation:
            rotated = _find_generation(sftp, settings.alerts_file, source_generation)
            if rotated:
                selected_path, selected_attr = rotated
                selected_is_rotated = True
            else:
                gap = True
                byte_offset = 0
        if selected_attr.st_size < byte_offset:
            gap = True
            byte_offset = 0

        remaining = min(MAX_ALERT_BYTES_PER_READ, max(0, selected_attr.st_size - byte_offset))
        finalized = selected_is_rotated and byte_offset + remaining >= selected_attr.st_size
        with sftp.open(selected_path, "rb") as remote_file:
            remote_file.seek(byte_offset)
            data = remote_file.read(remaining) if remaining else b""
        return SourceRead(
            data=data,
            source_generation=_file_generation(sftp, selected_path, selected_attr),
            start_offset=byte_offset,
            file_size=selected_attr.st_size,
            gap_detected=gap,
            finalized=finalized,
        )


def _regular_file(attributes: paramiko.SFTPAttributes) -> paramiko.SFTPAttributes:
    if not stat.S_ISREG(attributes.st_mode or 0) or attributes.st_size is None or attributes.st_size < 0:
        raise WazuhSourceError("The configured Wazuh alert path is not a regular file.")
    return attributes


def _generation_from_prefix(prefix: bytes) -> str:
    """Identify an append-only JSONL generation using its immutable first record.

    OpenSSH's SFTP v3 server does not expose inode/device fields through
    Paramiko. The first complete alert line remains stable as Wazuh appends and
    is different for a normal log rotation (alert timestamps are part of it).
    An empty or still-partial first line uses a sentinel until the line closes.
    Only the digest is retained; raw alert text is never logged or persisted as
    the source identity.
    """
    for raw_line in prefix.splitlines(keepends=True):
        if not raw_line.endswith(b"\n"):
            break
        line = raw_line[:-1].removesuffix(b"\r")
        if line:
            return f"sftp-v3:first-line-sha256:{hashlib.sha256(line).hexdigest()}"
    return "sftp-v3:pending-first-line"


def _file_generation(
    sftp: paramiko.SFTPClient,
    path: str,
    attributes: paramiko.SFTPAttributes,
) -> str:
    if attributes.st_size is None or attributes.st_size < 0:
        raise WazuhSourceError("The SFTP alert file has an invalid size.")
    prefix_length = min(attributes.st_size, MAX_ALERT_LINE_BYTES + 1)
    with sftp.open(path, "rb") as remote_file:
        prefix = remote_file.read(prefix_length) if prefix_length else b""
    if not isinstance(prefix, bytes):
        raise WazuhSourceError("The SFTP server returned invalid file identity data.")
    return _generation_from_prefix(prefix)


def _find_generation(
    sftp: paramiko.SFTPClient,
    alerts_file: str,
    source_generation: str,
) -> tuple[str, paramiko.SFTPAttributes] | None:
    directory = str(PurePosixPath(alerts_file).parent)
    prefix = PurePosixPath(alerts_file).name + "."
    entries = sftp.listdir_attr(directory)
    if len(entries) > MAX_ROTATED_FILES_TO_SCAN:
        raise WazuhSourceError("Too many rotated alert files to safely inspect.")
    for entry in entries:
        if not entry.filename or not entry.filename.startswith(prefix):
            continue
        if PurePosixPath(entry.filename).name != entry.filename or "/" in entry.filename or "\\" in entry.filename:
            continue
        candidate = f"{directory}/{entry.filename}"
        try:
            attributes = _regular_file(sftp.lstat(candidate))
            if _file_generation(sftp, candidate, attributes) == source_generation:
                return candidate, attributes
        except OSError:
            continue
    return None


@dataclass(frozen=True, slots=True)
class ParsedAlertLine:
    value: dict[str, Any]
    offset_start: int
    offset_end: int
    raw_sha256: str


@dataclass(frozen=True, slots=True)
class QuarantinedLine:
    offset_start: int
    offset_end: int
    digest_sha256: str
    reason: str


@dataclass(frozen=True, slots=True)
class ParseResult:
    records: tuple[ParsedAlertLine, ...]
    quarantined: tuple[QuarantinedLine, ...]
    next_offset: int
    discard_until_newline: bool
    pending_line_start: int | None
    pending_line_bytes: int
    pending_line_digest: str | None


def parse_json_lines(
    data: bytes,
    *,
    start_offset: int,
    discard_until_newline: bool = False,
    pending_line_start: int | None = None,
    pending_line_bytes: int = 0,
    pending_line_digest: str | None = None,
    finalized: bool = False,
    max_line_bytes: int = MAX_ALERT_LINE_BYTES,
) -> ParseResult:
    """Parse bounded JSONL, preserving incomplete tails and quarantining metadata only."""
    if start_offset < 0 or max_line_bytes < 1:
        raise ValueError("Invalid parser offset or line bound.")
    if len(data) > MAX_ALERT_BYTES_PER_READ:
        raise ValueError("Input exceeded the bounded read size.")
    records: list[ParsedAlertLine] = []
    quarantined: list[QuarantinedLine] = []
    cursor = 0
    next_offset = start_offset
    pending_digest = pending_line_digest
    pending_bytes = pending_line_bytes
    pending_start = pending_line_start
    discard = discard_until_newline

    while cursor < len(data):
        if discard:
            end = data.find(b"\n", cursor)
            chunk_end = len(data) if end < 0 else end + 1
            fragment = data[cursor:chunk_end]
            previous = bytes.fromhex(pending_digest) if pending_digest else b""
            pending_digest = hashlib.sha256(previous + fragment).hexdigest()
            pending_bytes += len(fragment)
            if end < 0:
                next_offset = start_offset + len(data)
                cursor = len(data)
                if finalized:
                    quarantined.append(
                        QuarantinedLine(
                            pending_start if pending_start is not None else next_offset - pending_bytes,
                            next_offset,
                            pending_digest,
                            "oversized_line_at_rotation",
                        )
                    )
                    discard = False
                    pending_digest = None
                    pending_bytes = 0
                    pending_start = None
                break
            quarantined.append(
                QuarantinedLine(
                    pending_start if pending_start is not None else next_offset,
                    start_offset + chunk_end,
                    pending_digest,
                    "oversized_line",
                )
            )
            next_offset = start_offset + chunk_end
            cursor = chunk_end
            discard = False
            pending_digest = None
            pending_bytes = 0
            pending_start = None
            continue

        end = data.find(b"\n", cursor)
        if end < 0:
            tail = data[cursor:]
            if finalized:
                if tail:
                    quarantined.append(
                        QuarantinedLine(
                            next_offset,
                            start_offset + len(data),
                            hashlib.sha256(tail).hexdigest(),
                            "truncated_line_at_rotation",
                        )
                    )
                    next_offset = start_offset + len(data)
                cursor = len(data)
                break
            # A raw NUL byte cannot occur in a valid JSON text. Unlike an
            # ordinary short tail, it cannot become a valid record by waiting
            # for more bytes, so quarantine its metadata and advance past the
            # observed bytes without modifying the source file.
            if b"\x00" in tail:
                previous = bytes.fromhex(pending_digest) if pending_digest else b""
                digest = hashlib.sha256(previous + tail).hexdigest()
                quarantined.append(
                    QuarantinedLine(
                        pending_start if pending_start is not None else next_offset,
                        start_offset + len(data),
                        digest,
                        "nul_byte_in_record",
                    )
                )
                next_offset = start_offset + len(data)
                discard = False
                pending_digest = None
                pending_bytes = 0
                pending_start = None
                cursor = len(data)
                break
            if len(tail) > max_line_bytes:
                discard = True
                pending_start = next_offset
                pending_bytes = len(tail)
                pending_digest = hashlib.sha256(tail).hexdigest()
                next_offset = start_offset + len(data)
            break

        raw_line = data[cursor:end]
        line_start = start_offset + cursor
        line_end = start_offset + end + 1
        line = raw_line[:-1] if raw_line.endswith(b"\r") else raw_line
        digest = hashlib.sha256(raw_line).hexdigest()
        if not line.strip():
            next_offset = line_end
            cursor = end + 1
            continue
        if len(line) > max_line_bytes:
            quarantined.append(QuarantinedLine(line_start, line_end, digest, "oversized_line"))
            next_offset = line_end
            cursor = end + 1
            continue
        try:
            decoded = line.decode("utf-8", errors="strict")
            value = json.loads(decoded)
        except (UnicodeDecodeError, json.JSONDecodeError):
            quarantined.append(QuarantinedLine(line_start, line_end, digest, "invalid_json"))
        else:
            if not isinstance(value, dict):
                quarantined.append(QuarantinedLine(line_start, line_end, digest, "invalid_record"))
            else:
                records.append(ParsedAlertLine(value, line_start, line_end, digest))
        next_offset = line_end
        cursor = end + 1

    return ParseResult(
        tuple(records), tuple(quarantined), next_offset, discard, pending_start, pending_bytes, pending_digest
    )


def severity_for_level(level: int | None) -> str:
    if level is None:
        return "unknown"
    if 0 <= level <= 4:
        return "low"
    if 5 <= level <= 7:
        return "medium"
    if 8 <= level <= 11:
        return "high"
    if 12 <= level <= 15:
        return "critical"
    return "unknown"


def normalize_alert(value: dict[str, Any], *, fallback_digest: str) -> dict[str, Any] | None:
    """Normalize a Wazuh 4.x JSON alert without inventing unknown data."""
    rule_value = value.get("rule")
    agent_value = value.get("agent")
    event_data_value = value.get("data")
    rule: dict[str, Any] = rule_value if isinstance(rule_value, dict) else {}
    agent: dict[str, Any] = agent_value if isinstance(agent_value, dict) else {}
    event_data: dict[str, Any] = event_data_value if isinstance(event_data_value, dict) else {}
    raw_id = value.get("id")
    external_id = str(raw_id).strip() if raw_id not in (None, "") else fallback_digest
    if len(external_id) > 180:
        external_id = hashlib.sha256(external_id.encode("utf-8", errors="replace")).hexdigest()
    raw_level = rule.get("level")
    level = raw_level if type(raw_level) is int and 0 <= raw_level <= 16 else None
    rule_id = str(rule.get("id", "unknown"))[:80] or "unknown"
    description = str(rule.get("description", "Unspecified Wazuh alert"))[:4000]
    if not description.strip():
        description = "Unspecified Wazuh alert"
    agent_external_id = str(agent.get("id", "")).strip()[:64] or None
    agent_name = str(agent.get("name", "")).strip()[:253] or None
    source_ip = _normalize_ip(event_data.get("srcip"))
    target_ip = _normalize_ip(event_data.get("dstip"))
    return {
        "external_id": external_id,
        "agent_external_id": agent_external_id,
        "agent_name": agent_name,
        "rule_id": rule_id,
        "rule_level": level,
        "severity": severity_for_level(level),
        "description": description,
        "source_ip": source_ip,
        "target_ip": target_ip,
        "event_at": _parse_timestamp(value.get("timestamp")),
        "raw_json": value,
    }


def _normalize_ip(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return None
