"""Bounded Wazuh source parsing and compatibility checks."""

from __future__ import annotations

import hashlib
import ssl
from pathlib import Path

import pytest

from app.integrations.wazuh import (
    AgentObservation,
    WazuhConfigurationError,
    WazuhManagerAPI,
    WazuhSettings,
    WazuhSFTPAlertSource,
    WazuhSourceError,
    _extract_manager_version,
    _generation_from_prefix,
    normalize_alert,
    parse_json_lines,
    severity_for_level,
)


def test_jsonl_parser_preserves_offsets_and_unicode_records() -> None:
    raw = '{"id":"fixture-1","description":"máy chủ thử nghiệm"}\r\n'.encode("utf-8")
    result = parse_json_lines(raw, start_offset=100)

    assert len(result.records) == 1
    record = result.records[0]
    assert record.value["description"] == "máy chủ thử nghiệm"
    assert record.offset_start == 100
    assert record.offset_end == 100 + len(raw)
    assert result.next_offset == record.offset_end
    assert not result.quarantined
    assert record.raw_sha256 == hashlib.sha256(raw[:-1]).hexdigest()


def test_parser_quarantines_malformed_non_object_and_invalid_utf8_without_payload() -> None:
    result = parse_json_lines(b"{bad}\n[]\n\xff\n", start_offset=7)

    assert not result.records
    assert [item.reason for item in result.quarantined] == ["invalid_json", "invalid_record", "invalid_json"]
    assert [(item.offset_start, item.offset_end) for item in result.quarantined] == [(7, 13), (13, 16), (16, 18)]
    assert all(len(item.digest_sha256) == 64 for item in result.quarantined)
    assert not any(hasattr(item, "payload") for item in result.quarantined)


def test_oversized_line_is_discarded_across_chunks_then_parser_resumes() -> None:
    first = parse_json_lines(b"0123456789", start_offset=20, max_line_bytes=8)
    second_bytes = b"tail\n{\"a\":1}\n"
    second = parse_json_lines(
        second_bytes,
        start_offset=30,
        discard_until_newline=first.discard_until_newline,
        pending_line_start=first.pending_line_start,
        pending_line_bytes=first.pending_line_bytes,
        pending_line_digest=first.pending_line_digest,
        max_line_bytes=8,
    )

    assert first.discard_until_newline
    assert second.quarantined[0].reason == "oversized_line"
    assert (second.quarantined[0].offset_start, second.quarantined[0].offset_end) == (20, 35)
    assert [record.value for record in second.records] == [{"a": 1}]
    assert not second.discard_until_newline


def test_finalized_oversized_line_is_quarantined_and_discard_state_clears() -> None:
    previous_digest = hashlib.sha256(b"oversized prefix").hexdigest()
    result = parse_json_lines(
        b"final tail",
        start_offset=16,
        discard_until_newline=True,
        pending_line_start=0,
        pending_line_bytes=16,
        pending_line_digest=previous_digest,
        finalized=True,
    )

    assert len(result.quarantined) == 1
    assert result.quarantined[0].reason == "oversized_line_at_rotation"
    assert result.quarantined[0].offset_start == 0
    assert result.quarantined[0].offset_end == 26
    assert not result.discard_until_newline
    assert result.pending_line_digest is None


def test_partial_and_finalized_truncated_lines_are_distinguished() -> None:
    partial = parse_json_lines(b'{"id":', start_offset=12)
    finalized = parse_json_lines(b'{"id":', start_offset=12, finalized=True)

    assert partial.next_offset == 12
    assert not partial.quarantined
    assert finalized.next_offset == 18
    assert [item.reason for item in finalized.quarantined] == ["truncated_line_at_rotation"]


def test_unterminated_nul_tail_is_quarantined_without_modifying_source() -> None:
    start_offset = 19_218_693
    raw = b"\x00" * 3_835

    result = parse_json_lines(raw, start_offset=start_offset)

    assert not result.records
    assert len(result.quarantined) == 1
    item = result.quarantined[0]
    assert item.reason == "nul_byte_in_record"
    assert (item.offset_start, item.offset_end) == (start_offset, start_offset + len(raw))
    assert item.digest_sha256 == hashlib.sha256(raw).hexdigest()
    assert result.next_offset == start_offset + len(raw)
    assert not result.discard_until_newline
    assert result.pending_line_start is None
    assert result.pending_line_bytes == 0
    assert result.pending_line_digest is None


def test_unterminated_valid_json_remains_pending() -> None:
    raw = b'{"id":"partial-record"'

    result = parse_json_lines(raw, start_offset=40)

    assert not result.records
    assert not result.quarantined
    assert result.next_offset == 40
    assert result.pending_line_start is None


@pytest.mark.parametrize(
    ("level", "expected"),
    [(0, "low"), (4, "low"), (5, "medium"), (7, "medium"), (8, "high"), (11, "high"), (12, "critical"), (15, "critical"), (16, "unknown"), (None, "unknown")],
)
def test_severity_bands_do_not_promote_unknown_or_non_detection_levels(level: int | None, expected: str) -> None:
    assert severity_for_level(level) == expected


def test_alert_normalization_does_not_infer_invalid_ip_or_timestamp() -> None:
    normalized = normalize_alert(
        {
            "id": "fixture-alert",
            "timestamp": "not-a-time",
            "rule": {"id": "rule-5", "level": 16, "description": "test event"},
            "agent": {"id": "003", "name": "isolated-fixture"},
            "data": {"srcip": "not-an-ip", "dstip": "192.0.2.10"},
        },
        fallback_digest="a" * 64,
    )

    assert normalized is not None
    assert normalized["severity"] == "unknown"
    assert normalized["rule_level"] == 16
    assert normalized["source_ip"] is None
    assert normalized["target_ip"] == "192.0.2.10"
    assert normalized["event_at"] is None


def test_fallback_alert_identity_is_stable_for_replayed_source_bytes() -> None:
    raw = b'{"timestamp":"2026-12-18T10:30:00Z","rule":{"id":"rule-5","level":5}}\n'
    first_record = parse_json_lines(raw, start_offset=0).records[0]
    replayed_record = parse_json_lines(raw, start_offset=0).records[0]
    first = normalize_alert(first_record.value, fallback_digest=first_record.raw_sha256)
    replayed = normalize_alert(replayed_record.value, fallback_digest=replayed_record.raw_sha256)

    assert first is not None and replayed is not None
    assert first["external_id"] == replayed["external_id"] == hashlib.sha256(raw[:-1]).hexdigest()


def test_wazuh_settings_report_unconfigured_and_reject_unsupported_version(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "WAZUH_API_URL", "WAZUH_API_USER", "WAZUH_API_PASSWORD", "WAZUH_API_CA_BUNDLE",
        "WAZUH_SSH_HOST", "WAZUH_SSH_USER", "WAZUH_SSH_KEY_FILE", "WAZUH_SSH_KNOWN_HOSTS",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("WAZUH_VERSION_LINE", "4.14")
    assert WazuhSettings.from_env().status == "not_configured"

    monkeypatch.setenv("WAZUH_VERSION_LINE", "5.0")
    with pytest.raises(WazuhConfigurationError):
        WazuhSettings.from_env()


def test_manager_version_contract_rejects_new_major_release() -> None:
    assert _extract_manager_version({"data": {"affected_items": [{"version": "v4.14.11"}]}}) == "4.14.11"
    assert _extract_manager_version({"data": {"affected_items": [{"version": "v5.0.0"}]}}) == "5.0.0"


class _FakeResponse:
    content = b"{}"

    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


class _FakeManagerClient:
    def __init__(self, version: str, agents: list[dict]) -> None:
        self.version = version
        self.agents = agents
        self.offsets: list[int] = []

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def post(self, path: str, *, auth: tuple[str, str]):
        assert path == "/security/user/authenticate"
        assert auth == ("read-only", "secret-for-test")
        return _FakeResponse({"data": {"token": "test-token"}})

    def get(self, path: str, *, params: dict | None = None, headers: dict | None = None):
        assert headers == {"Authorization": "Bearer test-token"}
        if path == "/manager/info":
            return _FakeResponse({"data": {"affected_items": [{"version": self.version}]}})
        assert path == "/agents"
        assert params is not None
        offset = params["offset"]
        self.offsets.append(offset)
        page = self.agents[offset : offset + params["limit"]]
        return _FakeResponse({"data": {"affected_items": page, "total_affected_items": len(self.agents)}})


def _manager_settings(ca_bundle: Path) -> WazuhSettings:
    return WazuhSettings(
        manager_key="isolated-test-manager",
        version_line="4.14",
        api_url="https://wazuh.test",
        api_username="read-only",
        api_password="secret-for-test",
        api_ca_bundle=ca_bundle,
        ssh_host="192.0.2.1",
        ssh_port=22,
        ssh_username="cyberlab_reader",
        ssh_key_file=ca_bundle,
        ssh_known_hosts=ca_bundle,
        alerts_file="/var/ossec/logs/alerts/alerts.json",
        status="configured_unverified",
        error_code=None,
    )


@pytest.fixture
def fake_tls_context(monkeypatch: pytest.MonkeyPatch) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    monkeypatch.setattr("app.integrations.wazuh.ssl.create_default_context", lambda **_kwargs: context)
    return context


def test_manager_api_verifies_actual_release_and_paginates_complete_inventory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    ca_bundle = tmp_path / "test-ca.pem"
    ca_bundle.write_text("fixture", encoding="utf-8")
    agents = [
        {"id": f"{index:03d}", "name": f"agent-{index}", "status": "active", "version": "v4.14.11"}
        for index in range(1, 502)
    ]
    fake_client = _FakeManagerClient("v4.14.11", agents)
    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", lambda **_kwargs: fake_client)

    result = WazuhManagerAPI(_manager_settings(ca_bundle)).list_agents()

    assert len(result) == 501
    assert result[0].external_id == "001"
    assert result[-1].external_id == "501"
    assert fake_client.offsets == [0, 500]


def test_manager_api_refuses_incompatible_actual_major_version(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    ca_bundle = tmp_path / "test-ca.pem"
    ca_bundle.write_text("fixture", encoding="utf-8")
    fake_client = _FakeManagerClient("v5.0.0", [])
    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", lambda **_kwargs: fake_client)

    with pytest.raises(WazuhSourceError, match="configured Wazuh source version"):
        WazuhManagerAPI(_manager_settings(ca_bundle)).list_agents()

    assert fake_client.offsets == []


def test_manager_api_maps_missing_optional_agent_fields_to_unknown(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    ca_bundle = tmp_path / "test-ca.pem"
    ca_bundle.write_text("fixture", encoding="utf-8")
    fake_client = _FakeManagerClient("v4.14.11", [{"id": "009", "name": "", "status": "new-status"}])
    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", lambda **_kwargs: fake_client)

    result = WazuhManagerAPI(_manager_settings(ca_bundle)).list_agents()

    assert result == [AgentObservation("009", "Agent 009", "unknown", None, None)]


def test_manager_api_maps_year_9999_manager_sentinel_to_unknown_timestamp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    ca_bundle = tmp_path / "test-ca.pem"
    ca_bundle.write_text("fixture", encoding="utf-8")
    fake_client = _FakeManagerClient(
        "v4.14.11",
        [
            {"id": "000", "name": "wazuh-manager", "status": "active", "lastKeepAlive": "9999-12-31T23:59:59+00:00"},
            {"id": "001", "name": "linux-agent", "status": "active", "lastKeepAlive": "2026-12-22T05:13:08+00:00"},
        ],
    )
    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", lambda **_kwargs: fake_client)

    result = WazuhManagerAPI(_manager_settings(ca_bundle)).list_agents()

    assert result[0].external_id == "000"
    assert result[0].last_seen_at is None
    assert result[1].last_seen_at is not None
    assert result[1].last_seen_at.year == 2026


def test_manager_api_uses_configured_ca_and_fails_closed_on_tls_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    import httpx

    ca_bundle = tmp_path / "manager-ca.pem"
    ca_bundle.write_text("isolated CA fixture", encoding="utf-8")
    settings = _manager_settings(ca_bundle)
    captured: dict[str, object] = {}

    class FailingTLSClient:
        def __init__(self, **kwargs) -> None:
            captured.update(kwargs)

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> None:
            return None

        def post(self, *_args, **_kwargs):
            raise httpx.ConnectError("isolated certificate verification failure")

    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", FailingTLSClient)
    with pytest.raises(WazuhSourceError, match="status lookup failed"):
        WazuhManagerAPI(settings).list_agents()

    assert captured["verify"] is fake_tls_context
    assert captured["follow_redirects"] is False
    assert captured["timeout"] == httpx.Timeout(5.0, connect=3.0)


def test_manager_api_invalid_credentials_fail_without_echoing_secret(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_tls_context: ssl.SSLContext
) -> None:
    import httpx

    ca_bundle = tmp_path / "manager-ca.pem"
    ca_bundle.write_text("isolated CA fixture", encoding="utf-8")
    settings = _manager_settings(ca_bundle)
    password = settings.api_password
    assert password is not None

    class InvalidCredentialClient:
        def __init__(self, **_kwargs) -> None:
            return None

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> None:
            return None

        def post(self, *_args, **_kwargs):
            request = httpx.Request("POST", "https://wazuh.test/security/user/authenticate")
            response = httpx.Response(401, request=request)
            raise httpx.HTTPStatusError(f"isolated rejection included {password}", request=request, response=response)

    monkeypatch.setattr("app.integrations.wazuh.httpx.Client", InvalidCredentialClient)
    with pytest.raises(WazuhSourceError) as error:
        WazuhManagerAPI(settings).list_agents()
    assert str(error.value) == "Wazuh agent status lookup failed."
    assert password not in str(error.value)


def test_sftp_source_requires_pinned_host_key_and_performs_only_bounded_reads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    calls: list[tuple[str, object]] = []
    payload = b'{"id":"read-only-fixture"}\n'

    class FakeRemoteFile(io.BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            calls.append(("read", size))
            return super().read(size)

    class FakeSFTP:
        def lstat(self, path: str):
            calls.append(("lstat", path))
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(payload)
            return attrs

        def open(self, path: str, mode: str):
            calls.append(("open", (path, mode)))
            return FakeRemoteFile(payload)

        def close(self) -> None:
            calls.append(("sftp-close", None))

        def put(self, *_args, **_kwargs):
            raise AssertionError("SFTP source must never upload data")

        def remove(self, *_args, **_kwargs):
            raise AssertionError("SFTP source must never delete remote data")

        def rename(self, *_args, **_kwargs):
            raise AssertionError("SFTP source must never rename remote data")

    class FakeSSHClient:
        def load_host_keys(self, path: str) -> None:
            calls.append(("known-hosts", path))

        def set_missing_host_key_policy(self, policy) -> None:
            calls.append(("host-key-policy", type(policy)))
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **kwargs) -> None:
            calls.append(("connect", kwargs))
            assert kwargs["hostname"] == "192.0.2.1"
            assert kwargs["allow_agent"] is False
            assert kwargs["look_for_keys"] is False
            assert kwargs["timeout"] == 4.0
            assert kwargs["banner_timeout"] == 4.0
            assert kwargs["auth_timeout"] == 4.0

        def open_sftp(self):
            calls.append(("open-sftp", None))
            return FakeSFTP()

        def close(self) -> None:
            calls.append(("ssh-close", None))

        def exec_command(self, *_args, **_kwargs):
            raise AssertionError("SSH source must never execute remote commands")

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    source = WazuhSFTPAlertSource(settings)
    initial = source.read(None, 0)
    result = source.read(initial.source_generation, 0)

    assert initial.data == b""
    assert initial.initial_history_skipped is True
    assert result.data == payload
    assert result.source_generation == _generation_from_prefix(payload)
    assert result.file_size == len(payload)
    assert ("read", len(payload)) in calls
    assert sum(name == "connect" for name, _value in calls) == 1
    assert sum(name == "open-sftp" for name, _value in calls) == 1
    assert ("known-hosts", str(known_hosts)) in calls
    assert ("host-key-policy", paramiko.RejectPolicy) in calls
    assert not any(name in {"put", "remove", "rename", "exec-command"} for name, _value in calls)
    source.close()
    assert sum(name == "sftp-close" for name, _value in calls) == 1
    assert sum(name == "ssh-close" for name, _value in calls) == 1


def test_sftp_source_reconnects_after_transport_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    payload = b'{"id":"reconnect-fixture"}\n'
    clients: list[object] = []
    sftp_closes = 0
    ssh_closes = 0

    class FakeSFTP:
        def __init__(self, *, fail: bool) -> None:
            self.fail = fail

        def lstat(self, _path: str):
            if self.fail:
                raise paramiko.SSHException("isolated transport failure")
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(payload)
            return attrs

        def open(self, _path: str, _mode: str):
            return io.BytesIO(payload)

        def close(self) -> None:
            nonlocal sftp_closes
            sftp_closes += 1

    class FakeSSHClient:
        def __init__(self) -> None:
            self.index = len(clients)
            clients.append(self)

        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, _policy) -> None:
            return None

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP(fail=self.index == 0)

        def close(self) -> None:
            nonlocal ssh_closes
            ssh_closes += 1

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    source = WazuhSFTPAlertSource(settings)

    with pytest.raises(WazuhSourceError, match="read-only SFTP connection failed"):
        source.read(None, 0)
    result = source.read(None, 0)
    source.close()

    assert result.initial_history_skipped is True
    assert result.file_size == len(payload)
    assert len(clients) == 2
    assert sftp_closes == 2
    assert ssh_closes == 2


def test_sftp_initial_cursor_inspection_rejects_file_rotation_during_identity_read(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    original_payload = b'{"id":"original-log-generation"}\n'
    rotated_payload = b'{"id":"rotated-log-generation-with-different-size"}\n'

    class RotatingSFTP:
        def __init__(self) -> None:
            self.lstat_calls = 0

        def lstat(self, _path: str):
            self.lstat_calls += 1
            payload = original_payload if self.lstat_calls == 1 else rotated_payload
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(payload)
            attrs.st_mtime = self.lstat_calls
            return attrs

        def open(self, _path: str, _mode: str):
            return io.BytesIO(original_payload)

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return RotatingSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    with pytest.raises(WazuhSourceError, match="changed during initial cursor inspection"):
        WazuhSFTPAlertSource(settings).read(None, 0)


def test_sftp_source_fails_closed_on_unknown_host_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)

    class RejectingSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            raise paramiko.SSHException("unknown host key")

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", RejectingSSHClient)
    with pytest.raises(WazuhSourceError, match="read-only SFTP connection failed"):
        WazuhSFTPAlertSource(settings).read("4:12", 0)


def test_sftp_source_marks_missing_file_as_unavailable_and_tolerates_short_read(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    payload = b'{"id":"bounded-short-read"}\n'

    class FakeSFTP:
        def lstat(self, _path: str):
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(payload)
            return attrs

        def open(self, _path: str, _mode: str):
            class ShortRemoteFile(io.BytesIO):
                def read(self, size: int | None = -1) -> bytes:
                    requested = super().read(size)
                    return requested[: max(1, len(requested) // 2)]

            return ShortRemoteFile(payload)

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    source = WazuhSFTPAlertSource(settings)
    initial = source.read(None, 0)
    short = source.read(initial.source_generation, 0)
    assert 0 < len(short.data) < len(payload)
    assert short.file_size == len(payload)
    assert short.source_generation == initial.source_generation
    assert short.gap_detected is False

    class MissingSFTP(FakeSFTP):
        def lstat(self, _path: str):
            raise FileNotFoundError("isolated absent source")

    class MissingSSHClient(FakeSSHClient):
        def open_sftp(self):
            return MissingSFTP()

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", MissingSSHClient)
    with pytest.raises(WazuhSourceError, match="read-only SFTP connection failed"):
        WazuhSFTPAlertSource(settings).read("4:12", 0)


def test_sftp_source_waits_for_initial_file_then_reads_first_alert_without_gap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    state: dict[str, bytes | None] = {"payload": None}

    class FakeSFTP:
        def lstat(self, _path: str):
            payload = state["payload"]
            if payload is None:
                raise FileNotFoundError("isolated source has not been created")
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(payload)
            return attrs

        def open(self, _path: str, _mode: str):
            payload = state["payload"]
            assert payload is not None
            return io.BytesIO(payload)

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    source = WazuhSFTPAlertSource(settings)
    initial = source.read(None, 0)
    assert initial.data == b""
    assert initial.source_generation == "sftp-v3:source-not-created"
    assert initial.start_offset == initial.file_size == 0
    assert initial.initial_history_skipped is False
    waiting = source.read(initial.source_generation, initial.start_offset)
    assert waiting.data == b""
    assert waiting.source_generation == initial.source_generation
    assert waiting.start_offset == waiting.file_size == 0
    assert waiting.gap_detected is False

    payload = b'{"id":"first-real-alert"}\n'
    state["payload"] = payload
    result = source.read(initial.source_generation, initial.start_offset)
    assert result.data == payload
    assert result.source_generation == _generation_from_prefix(payload)
    assert result.start_offset == 0
    assert result.file_size == len(payload)
    assert result.gap_detected is False


def test_sftp_source_reads_first_alert_when_initial_file_is_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    state: dict[str, bytes] = {"payload": b""}

    class FakeSFTP:
        def lstat(self, _path: str):
            attrs = paramiko.SFTPAttributes()
            attrs.st_mode = stat.S_IFREG | 0o640
            attrs.st_size = len(state["payload"])
            return attrs

        def open(self, _path: str, _mode: str):
            return io.BytesIO(state["payload"])

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    source = WazuhSFTPAlertSource(settings)
    initial = source.read(None, 0)
    assert initial.source_generation == "sftp-v3:pending-first-line"
    assert initial.start_offset == initial.file_size == 0
    assert initial.initial_history_skipped is False

    payload = b'{"id":"first-alert-in-empty-file"}\n'
    state["payload"] = payload
    result = source.read(initial.source_generation, initial.start_offset)
    assert result.data == payload
    assert result.source_generation == _generation_from_prefix(payload)
    assert result.start_offset == 0
    assert result.file_size == len(payload)
    assert result.gap_detected is False


def test_sftp_source_reads_matching_rotated_generation_without_inventing_a_gap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    rotated_payload = b'{"id":"rotated-generation"}\n'
    current_payload = b'{"id":"current-generation"}\n'

    def file_attributes(size: int) -> paramiko.SFTPAttributes:
        attrs = paramiko.SFTPAttributes()
        attrs.st_mode = stat.S_IFREG | 0o640
        attrs.st_size = size
        return attrs

    class FakeSFTP:
        def lstat(self, path: str):
            if path == settings.alerts_file:
                return file_attributes(len(current_payload))
            if path.endswith("alerts.json.1"):
                return file_attributes(len(rotated_payload))
            raise FileNotFoundError(path)

        def listdir_attr(self, _directory: str):
            rotated = paramiko.SFTPAttributes()
            rotated.filename = "alerts.json.1"
            return [rotated]

        def open(self, path: str, _mode: str):
            return io.BytesIO(rotated_payload if path.endswith("alerts.json.1") else current_payload)

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    result = WazuhSFTPAlertSource(settings).read(_generation_from_prefix(rotated_payload), 0)

    assert result.data == rotated_payload
    assert result.source_generation == _generation_from_prefix(rotated_payload)
    assert result.file_size == len(rotated_payload)
    assert result.finalized is True
    assert result.gap_detected is False


def test_sftp_source_starts_current_generation_at_zero_when_old_generation_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import io
    import stat

    import paramiko

    known_hosts = tmp_path / "known-hosts.pem"
    known_hosts.write_text("isolated fixture", encoding="utf-8")
    settings = _manager_settings(known_hosts)
    current_payload = b'{"id":"current-generation-after-unavailable-rotation"}\n'

    def file_attributes(size: int) -> paramiko.SFTPAttributes:
        attrs = paramiko.SFTPAttributes()
        attrs.st_mode = stat.S_IFREG | 0o640
        attrs.st_size = size
        return attrs

    class FakeSFTP:
        def lstat(self, path: str):
            if path == settings.alerts_file:
                return file_attributes(len(current_payload))
            raise FileNotFoundError(path)

        def listdir_attr(self, _directory: str):
            return []

        def open(self, path: str, _mode: str):
            assert path == settings.alerts_file
            return io.BytesIO(current_payload)

        def close(self) -> None:
            return None

    class FakeSSHClient:
        def load_host_keys(self, _path: str) -> None:
            return None

        def set_missing_host_key_policy(self, policy) -> None:
            assert isinstance(policy, paramiko.RejectPolicy)

        def connect(self, **_kwargs) -> None:
            return None

        def open_sftp(self):
            return FakeSFTP()

        def close(self) -> None:
            return None

    monkeypatch.setattr("app.integrations.wazuh.paramiko.SSHClient", FakeSSHClient)
    result = WazuhSFTPAlertSource(settings).read("sftp-v3:unavailable-old-generation", 7_654_321)

    assert result.data == current_payload
    assert result.source_generation == _generation_from_prefix(current_payload)
    assert result.start_offset == 0
    assert result.file_size == len(current_payload)
    assert result.gap_detected is True
    assert result.finalized is False


def test_sftp_generation_is_stable_for_appends_and_changes_after_rotation() -> None:
    first = b'{"timestamp":"2026-12-22T04:00:00Z","id":"first"}\n'
    appended = first + b'{"timestamp":"2026-12-22T04:00:03Z","id":"next"}\n'
    rotated = b'{"timestamp":"2026-12-22T04:01:00Z","id":"rotated"}\n'

    assert _generation_from_prefix(first) == _generation_from_prefix(appended)
    assert _generation_from_prefix(first) != _generation_from_prefix(rotated)
