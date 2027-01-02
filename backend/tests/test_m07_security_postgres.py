"""M07–M10 security workflows on a disposable PostgreSQL schema in cyberlab_test."""

from __future__ import annotations

import asyncio
import csv
import io
import json
import math
import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier, Event
from time import perf_counter
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from starlette.websockets import WebSocketDisconnect

from app.api.v1.auth import login_limiter
from app.api.v1.dependencies import get_session
from app.core.config import load_dotenv
from app.core.security import hash_password, hash_session_token
from app.database.engine import create_engine_for_url
from app.events.notifications import MAX_CONNECTIONS_PER_USER, NotificationHub, notification_hub
from app.integrations.wazuh import (
    MISSING_ALERT_SOURCE_GENERATION,
    AgentObservation,
    SourceRead,
    WazuhSettings,
    WazuhSourceError,
    parse_json_lines,
)
from app.main import create_app
from app.models.identity import AuditLog, AuthSession, Role, User
from app.models.inventory import Asset, Hypervisor, VirtualMachine, VirtualMachineAsset, VMJob
from app.models.metrics import ResourceMetric
from app.models.security import (
    AttackScenario,
    Incident,
    IncidentAlert,
    IncidentHistory,
    Notification,
    NotificationPreference,
    SecurityAgent,
    SecurityAlert,
    SecurityCheckpoint,
    SecurityPolicy,
    SecurityQuarantine,
    SimulationAlert,
    SimulationSession,
)
from app.services.auth import create_first_admin
from app.services.monitoring_history import record_host_sample
from app.services.security import (
    SecurityOperationError,
    SourceGenerationGap,
    add_incident_comment,
    create_incident,
    create_policy,
    initialize_checkpoint_skipping_existing_history,
    link_alert,
    persist_collector_batch,
    persist_initial_checkpoint,
    rebaseline_gap_checkpoint_at_eof,
    rebaseline_unavailable_checkpoint_at_eof,
    sync_agents,
    transition_incident,
)
from app.services.simulations import _elapsed_milliseconds
from app.tools.wazuh_cursor import _read_stable_eof, acquire_collector_lock, release_collector_lock
from app.workers.security_collector import ADVISORY_LOCK_KEY, SecurityCollectorWorker, UnresolvedSourceGap

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
    pytest.fail("TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are required; M07 tests cannot be skipped.")
TEST_URL = make_url(TEST_DATABASE_URL)
MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_URL.database != "cyberlab_test" or MIGRATION_URL.database != "cyberlab_test":
    pytest.fail("M07 automated tests may only connect to the dedicated cyberlab_test database.")
if TEST_URL.username == MIGRATION_URL.username:
    pytest.fail("M07 tests require separate runtime and migration database roles.")


@pytest.fixture(autouse=True)
def isolate_external_wazuh_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep PostgreSQL API tests independent from the operator's live .env."""
    for name in (
        "WAZUH_MANAGER_KEY",
        "WAZUH_VERSION_LINE",
        "WAZUH_API_URL",
        "WAZUH_API_USER",
        "WAZUH_API_PASSWORD",
        "WAZUH_API_CA_BUNDLE",
        "WAZUH_SSH_HOST",
        "WAZUH_SSH_PORT",
        "WAZUH_SSH_USER",
        "WAZUH_SSH_KEY_FILE",
        "WAZUH_SSH_KNOWN_HOSTS",
        "WAZUH_ALERTS_FILE",
        "WAZUH_POLL_SECONDS",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CYBERLAB_SECURITY_COLLECTOR_ENABLED", "false")


@dataclass
class M07Environment:
    client: TestClient
    application: FastAPI
    factory: sessionmaker[Session]
    runtime_engine: Engine
    migration_engine: Engine
    schema: str
    admin_username: str


@pytest.fixture(scope="module")
def m07_environment() -> Iterator[M07Environment]:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m07_test_{uuid4().hex}"
    admin_username = f"m07-admin-{uuid4().hex[:8]}"
    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m07-test-migration")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m07-test-runtime")
    os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
    os.environ["MIGRATION_SCHEMA"] = schema
    os.environ["CYBERLAB_RUNTIME_ROLE"] = TEST_URL.username or ""
    try:
        with runtime_engine.connect() as connection:
            database, is_superuser, server_addr = connection.execute(
                text(
                    "SELECT current_database(), role.rolsuper, inet_server_addr()::text "
                    "FROM pg_roles role WHERE role.rolname=current_user"
                )
            ).one()
            if database != "cyberlab_test" or is_superuser or (server_addr or "").split("/")[0] not in {"127.0.0.1", "::1"}:
                pytest.fail("M07 requires a loopback PostgreSQL connection to cyberlab_test as a non-superuser.")
            if connection.scalar(text("SELECT count(*) FROM pg_auth_members WHERE member=current_user::regrole::oid")):
                pytest.fail("M07 runtime test role must have no inherited or assumable database roles.")
        with migration_engine.connect() as connection:
            database, is_superuser, server_addr = connection.execute(
                text(
                    "SELECT current_database(), role.rolsuper, inet_server_addr()::text "
                    "FROM pg_roles role WHERE role.rolname=current_user"
                )
            ).one()
            if database != "cyberlab_test" or is_superuser or (server_addr or "").split("/")[0] not in {"127.0.0.1", "::1"}:
                pytest.fail("M07 requires a loopback PostgreSQL migration connection in cyberlab_test.")
        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')

        @event.listens_for(runtime_engine, "connect")
        def set_test_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{schema}"')
                dbapi_connection.commit()
            finally:
                cursor.close()

        runtime_engine.dispose()
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "head")
        factory = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
        with factory() as session:
            create_first_admin(session, admin_username, "M07 Isolated Administrator", "M07-isolated-admin-password")
        application = create_app()

        def override_session():
            with factory() as session:
                yield session

        application.dependency_overrides[get_session] = override_session
        with TestClient(application) as client:
            yield M07Environment(client, application, factory, runtime_engine, migration_engine, schema, admin_username)
    finally:
        try:
            with migration_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            migration_engine.dispose()
            runtime_engine.dispose()
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value


def _login(environment: M07Environment, username: str, password: str = "M07-isolated-admin-password") -> dict[str, str]:
    login_limiter.clear("testclient:ip")
    login_limiter.clear(f"testclient:account:{username}")
    response = environment.client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": response.json()["csrf_token"]}


def _alert_line(
    external_id: str,
    *,
    level: int = 10,
    rule_id: str = "fixture-rule",
    groups: list[str] | None = None,
    description: str = "isolated M07 fixture event",
    timestamp: datetime | None = None,
) -> bytes:
    rule: dict[str, object] = {"id": rule_id, "level": level, "description": description}
    if groups is not None:
        rule["groups"] = groups
    payload = {
        "id": external_id,
        "timestamp": (timestamp or datetime(2026, 12, 18, 10, 30, tzinfo=UTC)).isoformat().replace("+00:00", "Z"),
        "rule": rule,
        "agent": {"id": "007", "name": "isolated-test-agent"},
        "data": {"srcip": "192.0.2.10", "dstip": "192.0.2.20"},
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def test_dashboard_uses_collector_alerts_incidents_and_source_state(
    m07_environment: M07Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    manager_key = f"dashboard-{uuid4().hex[:8]}"
    generation = "isolated-dashboard:inode"
    event_at = datetime.now(UTC).replace(microsecond=0)
    monkeypatch.setenv("WAZUH_MANAGER_KEY", manager_key)
    monkeypatch.setenv("WAZUH_VERSION_LINE", "4.14")
    monkeypatch.setenv("WAZUH_API_URL", "https://wazuh.isolated.test")
    monkeypatch.setenv("WAZUH_API_USER", "isolated-reader")
    monkeypatch.setenv("WAZUH_API_PASSWORD", "isolated-only-test-value")
    monkeypatch.setenv("WAZUH_API_CA_BUNDLE", "isolated-ca.pem")
    monkeypatch.setenv("WAZUH_SSH_HOST", "192.0.2.1")
    monkeypatch.setenv("WAZUH_SSH_USER", "isolated-reader")
    monkeypatch.setenv("WAZUH_SSH_KEY_FILE", "isolated-key")
    monkeypatch.setenv("WAZUH_SSH_KNOWN_HOSTS", "isolated-known-hosts")

    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        create_policy(
            session,
            admin,
            {"name": f"dashboard-policy-{uuid4().hex[:8]}", "min_rule_level": 8, "enabled": True, "auto_incident": True},
            "dashboard-policy-create",
        )
        assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)

    line = _alert_line(
        f"dashboard-fim-{uuid4().hex[:8]}", rule_id="554", groups=["syscheck", "syscheck_entry_added"],
        timestamp=event_at,
    )
    status_line = _alert_line(
        f"dashboard-status-{uuid4().hex[:8]}", level=2, rule_id="502", groups=["ossec"], timestamp=event_at,
    )
    unknown_line = _alert_line(
        f"dashboard-unknown-{uuid4().hex[:8]}", level=3, rule_id="7000", groups=["syslog"], timestamp=event_at,
    )
    source_bytes = line + status_line + unknown_line
    parsed = parse_json_lines(source_bytes, start_offset=0)
    with m07_environment.factory() as session:
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=0,
            source_generation=generation,
            file_size=len(source_bytes),
            parse_result=parsed,
            gap_detected=False,
        )
        assert result == {"alerts": 3, "quarantined": 0, "incidents": 1}

    _login(m07_environment, m07_environment.admin_username)
    dashboard = m07_environment.client.get("/api/v1/dashboard")
    alerts = m07_environment.client.get("/api/v1/security/alerts")
    source = m07_environment.client.get("/api/v1/security/status")
    assert dashboard.status_code == alerts.status_code == source.status_code == 200
    body = dashboard.json()
    assert body["alerts_total"] == body["alerts"]["total"] == alerts.json()["total"] == 3
    assert body["alerts_open"] == body["alerts"]["open"] == 3
    assert body["alerts"]["visible"] is True
    assert body["alerts"]["by_category"] == {"security_event": 1, "system_status": 1, "unclassified": 1}
    assert body["alerts"]["source_status"] == source.json()["source_status"] == "healthy"
    assert body["alerts"]["last_received_at"] == source.json()["last_alert_at"]
    severity = alerts.json()["items"][0]["severity"]
    assert body["alerts"]["by_severity"][severity] >= 1
    assert sum(body["alerts"]["by_severity"].values()) == 3
    matching_day = next(item for item in body["alerts"]["by_day"] if item["day"] == event_at.date().isoformat())
    assert matching_day["total"] == 3
    assert len(body["alerts"]["by_day"]) == 7
    assert body["incidents"] == {"total": 1, "open": 1, "investigating": 0, "resolved": 0, "closed": 0}
    assert body["incidents"]["open"] == m07_environment.client.get("/api/v1/incidents").json()["total"]
    with m07_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(Notification)) == 1


def test_dashboard_hides_security_aggregates_without_summary_permission(m07_environment: M07Environment) -> None:
    username = f"dash-reader-{uuid4().hex[:8]}"
    role_name = f"dash-{uuid4().hex[:8]}"
    with m07_environment.migration_engine.begin() as connection:
        connection.exec_driver_sql(f'SET LOCAL search_path TO "{m07_environment.schema}"')
        connection.exec_driver_sql(
            "SELECT setval(pg_get_serial_sequence('roles', 'id'), (SELECT MAX(id) FROM roles), true)"
        )
        connection.exec_driver_sql(
            "SELECT setval(pg_get_serial_sequence('users', 'id'), (SELECT MAX(id) FROM users), true)"
        )
        role_id = connection.execute(
            text("INSERT INTO roles (name) VALUES (:name) RETURNING id"), {"name": role_name}
        ).scalar_one()
        permission_id = connection.execute(
            text("SELECT id FROM permissions WHERE code = 'inventory:read'")
        ).scalar_one()
        connection.execute(
            text("INSERT INTO role_permissions (role_id, permission_id) VALUES (:role_id, :permission_id)"),
            {"role_id": role_id, "permission_id": permission_id},
        )
        connection.execute(
            text(
                "INSERT INTO users (username, password_hash, display_name, role_id, active) "
                "VALUES (:username, :password_hash, :display_name, :role_id, true)"
            ),
            {
                "username": username,
                "password_hash": hash_password("dashboard-inventory-password"),
                "display_name": "Dashboard Inventory Reader",
                "role_id": role_id,
            },
        )

    headers = _login(m07_environment, username, "dashboard-inventory-password")
    response = m07_environment.client.get("/api/v1/dashboard", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["alerts"] == {
        "visible": False,
        "open": None,
        "total": None,
        "source_status": "restricted",
        "last_received_at": None,
        "by_category": None,
        "by_severity": None,
        "by_day": [],
    }
    assert body["alerts_open"] is None
    assert body["alerts_total"] is None
    assert body["incidents"] is None


def test_admin_password_reset_revokes_sessions_and_never_audits_secret(m07_environment: M07Environment) -> None:
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    roles = m07_environment.client.get("/api/v1/roles").json()["items"]
    viewer_role_id = next(item["id"] for item in roles if item["name"] == "viewer")
    created = m07_environment.client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "username": f"reset-user-{uuid4().hex[:8]}",
            "display_name": "Reset User",
            "password": "old-password-value",
            "role_id": viewer_role_id,
        },
    )
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]
    username = created.json()["username"]

    _login(m07_environment, username, "old-password-value")
    with m07_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(AuthSession).where(AuthSession.user_id == user_id)) == 1

    admin_headers = _login(m07_environment, m07_environment.admin_username)
    new_password = "new-test-password-2026"
    reset = m07_environment.client.post(
        f"/api/v1/users/{user_id}/reset-password",
        headers=admin_headers,
        json={"new_password": new_password},
    )
    assert reset.status_code == 204, reset.text
    with m07_environment.factory() as session:
        sessions = session.scalars(select(AuthSession).where(AuthSession.user_id == user_id)).all()
        assert sessions and all(item.revoked_at is not None for item in sessions)
        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "users.password.reset",
                AuditLog.entity_id == str(user_id),
                AuditLog.result == "success",
            )
        )
        assert audit is not None
        assert "new_password" not in str(audit.details_json)
        assert new_password not in str(audit.details_json)

    old_login = m07_environment.client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": "old-password-value"},
    )
    assert old_login.status_code == 401
    new_login = m07_environment.client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": new_password},
    )
    assert new_login.status_code == 200

def test_password_reset_rejects_non_admin_and_short_password(m07_environment: M07Environment) -> None:
    _login(m07_environment, m07_environment.admin_username)
    viewer_role_id = next(
        item["id"] for item in m07_environment.client.get("/api/v1/roles").json()["items"] if item["name"] == "viewer"
    )
    viewer = m07_environment.client.post(
        "/api/v1/users",
        headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": m07_environment.client.get("/api/v1/auth/me").json()["csrf_token"]},
        json={
            "username": f"reset-viewer-{uuid4().hex[:8]}",
            "display_name": "Reset Viewer",
            "password": "viewer-password-value",
            "role_id": viewer_role_id,
        },
    )
    assert viewer.status_code == 201, viewer.text
    user_id = viewer.json()["id"]

    admin_headers = _login(m07_environment, m07_environment.admin_username)
    too_short = m07_environment.client.post(
        f"/api/v1/users/{user_id}/reset-password", headers=admin_headers, json={"new_password": "short"}
    )
    assert too_short.status_code == 422
    viewer_headers = _login(m07_environment, viewer.json()["username"], "viewer-password-value")
    forbidden = m07_environment.client.post(
        f"/api/v1/users/{user_id}/reset-password", headers=viewer_headers, json={"new_password": "new-viewer-password"}
    )
    assert forbidden.status_code == 403


def test_resource_metric_history_returns_only_persisted_bounded_postgres_samples(
    m07_environment: M07Environment,
) -> None:
    now = datetime.now(UTC).replace(microsecond=0)
    for captured_at, cpu, ram, disk in (
        (now - timedelta(hours=48), 1.0, 2.0, 3.0),
        (now - timedelta(hours=2), 14.5, 63.0, 40.0),
        (now - timedelta(hours=1), 18.0, 65.0, 41.0),
    ):
        with m07_environment.factory() as session:
            record_host_sample(
                session,
                {
                    "captured_at": captured_at,
                    "cpu_percent": cpu,
                    "memory_percent": ram,
                    "storage_used_gb": disk,
                    "storage_total_gb": 100.0,
                },
            )

    _login(m07_environment, m07_environment.admin_username)
    response = m07_environment.client.get("/api/v1/monitoring/history?hours=24")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["hours"] == 24
    assert body["total"] == 2
    assert [item["cpu_pct"] for item in body["items"]] == [14.5, 18.0]
    assert [item["disk_pct"] for item in body["items"]] == [40.0, 41.0]
    assert [item["sampled_at"] for item in body["items"]] == sorted(item["sampled_at"] for item in body["items"])
    assert m07_environment.client.get("/api/v1/monitoring/history?hours=0").status_code == 422
    with m07_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(ResourceMetric)) == 3


def _worker_settings(manager_key: str) -> WazuhSettings:
    return WazuhSettings(
        manager_key=manager_key,
        version_line="4.14",
        api_url="https://wazuh.isolated.test",
        api_username="test-read-only",
        api_password="test-secret-never-logged",
        api_ca_bundle=Path("isolated-ca.pem"),
        ssh_host="192.0.2.1",
        ssh_port=22,
        ssh_username="test-reader",
        ssh_key_file=Path("isolated-key.pem"),
        ssh_known_hosts=Path("isolated-known-hosts"),
        alerts_file="/var/ossec/logs/alerts/alerts.json",
        status="configured_unverified",
        error_code=None,
    )


class _FixtureAlertSource:
    def __init__(self, existing_size: int, new_data: bytes = b"", *, fail_first: bool = False) -> None:
        self.generation = "isolated-device:inode-7"
        self.existing_size = existing_size
        self.new_data = new_data
        self.fail_first = fail_first
        self.calls: list[tuple[str | None, int]] = []
        self.close_calls = 0

    def close(self) -> None:
        self.close_calls += 1

    def read(self, source_generation: str | None, byte_offset: int) -> SourceRead:
        self.calls.append((source_generation, byte_offset))
        if self.fail_first:
            self.fail_first = False
            raise WazuhSourceError("isolated source unavailable")
        if source_generation is None:
            return SourceRead(
                data=b"",
                source_generation=self.generation,
                start_offset=self.existing_size,
                file_size=self.existing_size,
                initial_history_skipped=self.existing_size > 0,
            )
        start = self.existing_size
        data = self.new_data if byte_offset == start else b""
        end = start + len(data)
        return SourceRead(data, self.generation, byte_offset, max(self.existing_size, end))


class _FixtureAgentAPI:
    def __init__(self) -> None:
        self.calls = 0

    def list_agents(self) -> list[AgentObservation]:
        self.calls += 1
        return [AgentObservation("009", "fixture-agent", "active", None, "4.14.11")]


def test_m07_migrations_are_idempotent_and_create_expected_schema(m07_environment: M07Environment) -> None:
    with m07_environment.migration_engine.connect() as connection:
        connection.exec_driver_sql(f'SET search_path TO "{m07_environment.schema}"')
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert revision == "20261221_03"
        expected = {
            "security_agents", "security_alerts", "security_source_checkpoints", "security_quarantine",
            "security_policies", "incidents", "incident_alerts", "incident_comments", "incident_history", "notifications",
            "notification_preferences",
            "attack_scenarios", "simulation_sessions", "simulation_alerts", "simulation_results",
            "resource_metrics",
            "asset_groups", "asset_tags", "asset_tag_links",
        }
        present = set(connection.execute(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema=:schema"),
            {"schema": m07_environment.schema},
        ).scalars())
        assert expected <= present
        jsonb_type = connection.execute(
            text(
                "SELECT udt_name FROM information_schema.columns "
                "WHERE table_schema=:schema AND table_name='security_alerts' AND column_name='raw_json'"
            ),
            {"schema": m07_environment.schema},
        ).scalar_one()
        assert jsonb_type == "jsonb"
        expected_indexes = {
            "ix_security_agents_status",
            "ix_security_agents_asset",
            "ix_security_alerts_event",
            "ix_security_alerts_triage_event",
            "ix_security_alerts_agent_event",
            "ix_security_alerts_severity_event",
            "ix_security_quarantine_created",
            "ix_security_policies_enabled",
            "ix_incidents_status_updated",
            "ix_incidents_assignee_status",
            "ix_incident_comments_incident_created",
            "ix_incident_history_incident_created",
            "ix_notifications_user_created",
            "ix_notifications_user_unread_created",
            "ix_attack_scenarios_enabled", "ix_simulation_sessions_user_created",
            "ix_simulation_sessions_target_status", "uq_simulation_sessions_running_target",
            "ix_simulation_alerts_alert",
            "ix_resource_metrics_sampled_at",
        }
        actual_indexes = set(
            connection.execute(
                text("SELECT indexname FROM pg_indexes WHERE schemaname=:schema"),
                {"schema": m07_environment.schema},
            ).scalars()
        )
        assert expected_indexes <= actual_indexes
        runtime_role = os.environ["CYBERLAB_RUNTIME_ROLE"]
        metric_privileges = connection.execute(
            text(
                "SELECT has_table_privilege(:role, :table, 'SELECT'), "
                "has_table_privilege(:role, :table, 'INSERT'), "
                "has_table_privilege(:role, :table, 'UPDATE'), "
                "has_table_privilege(:role, :table, 'DELETE'), "
                "has_schema_privilege(:role, :schema, 'CREATE'), "
                "has_sequence_privilege(:role, pg_get_serial_sequence(:table, 'id'), 'USAGE')"
            ),
            {
                "role": runtime_role,
                "table": f"{m07_environment.schema}.resource_metrics",
                "schema": m07_environment.schema,
            },
        ).one()
        assert metric_privileges == (True, True, False, False, False, True)

    config = Config(str(Path(__file__).resolve().parents[1] / "migrations" / "alembic.ini"))
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    command.upgrade(config, "head")
    command.check(config)
    with m07_environment.migration_engine.connect() as connection:
        connection.exec_driver_sql(f'SET search_path TO "{m07_environment.schema}"')
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261221_03"


def test_m07_additive_migrations_preserve_predecessor_application_rows(m07_environment: M07Environment) -> None:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m07_test_{uuid4().hex}"
    previous_schema = os.environ.get("MIGRATION_SCHEMA")
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m07-upgrade-test")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m07-upgrade-runtime")
    with migration_engine.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')

    @event.listens_for(runtime_engine, "connect")
    def set_schema(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute(f'SET search_path TO "{schema}"')
            dbapi_connection.commit()
        finally:
            cursor.close()

    runtime_engine.dispose()
    factory = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
    config = Config(str(backend / "migrations" / "alembic.ini"))
    config.set_main_option("script_location", str(backend / "migrations"))
    try:
        os.environ["MIGRATION_SCHEMA"] = schema
        command.upgrade(config, "20261218_01")
        with factory() as session:
            username = f"m07-upgrade-admin-{uuid4().hex[:8]}"
            admin = create_first_admin(session, username, "Migration Sentinel", "M07-upgrade-sentinel-password")
            hostname = f"migration-{uuid4().hex[:8]}.example.test"
            asset_id = session.execute(
                text(
                    "INSERT INTO assets (name, hostname, hostname_normalized, asset_type, criticality) "
                    "VALUES (:name, :hostname, :hostname_normalized, 'server', 'unknown') RETURNING id"
                ),
                {
                    "name": f"Migration sentinel asset {uuid4().hex[:8]}",
                    "hostname": hostname,
                    "hostname_normalized": hostname.casefold(),
                },
            ).scalar_one()
            user_id = admin.id
            session.commit()

        command.upgrade(config, "head")
        command.check(config)
        with factory() as session:
            assert session.scalar(select(User.id).where(User.id == user_id)) == user_id
            assert session.scalar(select(Asset.id).where(Asset.id == asset_id)) == asset_id
            assert session.scalar(select(func.count()).select_from(User)) == 1
            assert session.scalar(select(func.count()).select_from(Asset)) == 1
            assert session.scalar(select(func.count()).select_from(SecurityAlert)) == 0
    finally:
        if previous_schema is None:
            os.environ.pop("MIGRATION_SCHEMA", None)
        else:
            os.environ["MIGRATION_SCHEMA"] = previous_schema
        runtime_engine.dispose()
        try:
            with migration_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            migration_engine.dispose()


def test_runtime_role_cannot_rewrite_evidence_or_history(m07_environment: M07Environment) -> None:
    with m07_environment.runtime_engine.connect() as connection:
        privileges = connection.execute(
            text(
                "SELECT has_table_privilege(current_user,:alert,'SELECT'), "
                "has_table_privilege(current_user,:alert,'INSERT'), "
                "has_table_privilege(current_user,:alert,'UPDATE'), "
                "has_table_privilege(current_user,:alert,'DELETE'), "
                "has_column_privilege(current_user,:alert,'triage_status','UPDATE'), "
                "has_column_privilege(current_user,:alert,'raw_json','UPDATE'), "
                "has_table_privilege(current_user,:history,'UPDATE'), "
                "has_table_privilege(current_user,:history,'DELETE'), "
                "has_table_privilege(current_user,:comment,'UPDATE'), "
                "has_table_privilege(current_user,:comment,'DELETE'), "
                "has_schema_privilege(current_user,:schema,'CREATE')"
            ),
            {
                "alert": f"{m07_environment.schema}.security_alerts",
                "history": f"{m07_environment.schema}.incident_history",
                "comment": f"{m07_environment.schema}.incident_comments",
                "schema": m07_environment.schema,
            },
        ).one()
        assert privileges == (True, True, False, False, True, False, False, False, False, False, False)
        assert connection.scalar(text("SELECT count(*) FROM pg_auth_members WHERE member=current_user::regrole::oid")) == 0


def test_collector_batch_deduplicates_atomically_and_quarantines_bad_lines(m07_environment: M07Environment) -> None:
    manager_key = f"test-fixture-{uuid4().hex[:8]}"
    source_generation = "test-device:test-inode"
    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        create_policy(
            session,
            admin,
            {"name": f"test-policy-{uuid4().hex[:8]}", "min_rule_level": 8, "enabled": True, "auto_incident": True},
            "test-policy-create",
        )
        session.add(SecurityAgent(
            manager_key=manager_key,
            external_id="007",
            name="isolated-test-agent",
            status="active",
            manager_version="4.14.11",
        ))
        session.commit()
        assert persist_initial_checkpoint(session, manager_key, source_generation, 0, 0, False)

    first_bytes = _alert_line("isolated-alert-001")
    first_parse = parse_json_lines(first_bytes, start_offset=0)
    with m07_environment.factory() as session:
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=source_generation,
            expected_offset=0,
            source_generation=source_generation,
            file_size=len(first_bytes),
            parse_result=first_parse,
            gap_detected=False,
        )
        assert result == {"alerts": 1, "quarantined": 0, "incidents": 1}

    with m07_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 1
        incident_ids = select(Incident.id).join(IncidentAlert).join(SecurityAlert).where(
            SecurityAlert.manager_key == manager_key
        )
        assert session.scalar(
            select(func.count()).select_from(Incident).where(Incident.id.in_(incident_ids))
        ) == 1
        assert session.scalar(
            select(func.count()).select_from(Notification).where(Notification.incident_id.in_(incident_ids))
        ) == 1
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None and checkpoint.byte_offset == len(first_bytes)

    replay = parse_json_lines(first_bytes, start_offset=len(first_bytes))
    with m07_environment.factory() as session:
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=source_generation,
            expected_offset=len(first_bytes),
            source_generation=source_generation,
            file_size=2 * len(first_bytes),
            parse_result=replay,
            gap_detected=False,
        )
        assert result == {"alerts": 0, "quarantined": 0, "incidents": 0}

    malformed = parse_json_lines(b"{malformed secret-looking payload}\n", start_offset=2 * len(first_bytes))
    with m07_environment.factory() as session:
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=source_generation,
            expected_offset=2 * len(first_bytes),
            source_generation=source_generation,
            file_size=2 * len(first_bytes) + malformed.next_offset - 2 * len(first_bytes),
            parse_result=malformed,
            gap_detected=False,
        )
        assert result == {"alerts": 0, "quarantined": 1, "incidents": 0}
        quarantined = session.scalar(select(SecurityQuarantine).where(SecurityQuarantine.manager_key == manager_key))
        assert quarantined is not None and quarantined.reason == "invalid_json"
        assert not hasattr(quarantined, "raw_payload")
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 1

    nul_start = malformed.next_offset
    nul_tail = parse_json_lines(b"\x00" * 3_835, start_offset=nul_start)
    with m07_environment.factory() as session:
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=source_generation,
            expected_offset=nul_start,
            source_generation=source_generation,
            file_size=nul_tail.next_offset,
            parse_result=nul_tail,
            gap_detected=False,
        )
        assert result == {"alerts": 0, "quarantined": 1, "incidents": 0}
        nul_quarantine = session.scalar(
            select(SecurityQuarantine).where(
                SecurityQuarantine.manager_key == manager_key,
                SecurityQuarantine.reason == "nul_byte_in_record",
            )
        )
        assert nul_quarantine is not None
        assert (nul_quarantine.offset_start, nul_quarantine.offset_end) == (nul_start, nul_start + 3_835)
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None and checkpoint.byte_offset == nul_start + 3_835
        assert checkpoint.pending_line_bytes == 0 and checkpoint.pending_line_start is None
        assert session.scalar(
            select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)
        ) == 1


def test_collector_generation_change_records_gap_without_importing_new_file(m07_environment: M07Environment) -> None:
    manager_key = f"generation-gap-{uuid4().hex[:8]}"
    previous_generation = "isolated-previous-generation"
    current_generation = "isolated-current-generation"
    previous_offset = 12_345
    raw = _alert_line("generation-gap-alert", level=3, description="isolated low-severity fixture")

    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(
            session, manager_key, previous_generation, previous_offset, previous_offset, False
        )

    class RotatedSource:
        def __init__(self) -> None:
            self.calls = 0

        def read(self, source_generation: str | None, byte_offset: int) -> SourceRead:
            self.calls += 1
            assert source_generation == previous_generation
            assert byte_offset == previous_offset
            return SourceRead(
                data=raw,
                source_generation=current_generation,
                start_offset=0,
                file_size=len(raw),
                gap_detected=True,
            )

    source = RotatedSource()
    worker = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=lambda _settings: source,
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )
    with pytest.raises(UnresolvedSourceGap):
        worker.run_once()
    assert source.calls == 1

    with m07_environment.factory() as session:
        alert = session.scalar(
            select(SecurityAlert).where(
                SecurityAlert.manager_key == manager_key,
                SecurityAlert.external_id == "generation-gap-alert",
            )
        )
        assert alert is None
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == previous_generation
        assert checkpoint.byte_offset == previous_offset
        assert checkpoint.observed_file_size == len(raw)
        assert checkpoint.source_status == "gap"
        assert checkpoint.error_code == "source_gap"
        assert checkpoint.gap_detected is True


def test_collector_does_not_read_or_advance_an_existing_gap_checkpoint(m07_environment: M07Environment) -> None:
    manager_key = f"existing-gap-{uuid4().hex[:8]}"
    generation = "isolated-existing-gap-generation"
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=generation,
                byte_offset=1234,
                observed_file_size=5678,
                source_status="gap",
                error_code="source_gap",
                gap_detected=True,
                initial_history_skipped=True,
            )
        )
        session.commit()

    class MustNotReadSource:
        calls = 0

        def read(self, source_generation: str | None, byte_offset: int) -> SourceRead:
            self.calls += 1
            raise AssertionError("Collector must not read a source while the persisted gap is unresolved.")

    source = MustNotReadSource()
    worker = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=lambda _settings: source,
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )
    with pytest.raises(UnresolvedSourceGap):
        worker.run_once()
    assert source.calls == 0
    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == 1234
        assert checkpoint.source_status == "gap"
        assert checkpoint.gap_detected is True
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 0


def test_collector_batch_rejects_gap_even_if_called_directly(m07_environment: M07Environment) -> None:
    manager_key = f"batch-gap-guard-{uuid4().hex[:8]}"
    generation = "isolated-batch-gap-generation"
    raw = _alert_line("must-not-persist-across-gap", level=5)
    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)

    with m07_environment.factory() as session, pytest.raises(SourceGenerationGap):
        persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=0,
            source_generation="isolated-new-generation",
            file_size=len(raw),
            parse_result=parse_json_lines(raw, start_offset=0),
            gap_detected=True,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == 0
        assert checkpoint.gap_detected is False
        assert session.scalar(
            select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)
        ) == 0


def test_collector_transaction_rolls_back_alert_and_cursor_together(m07_environment: M07Environment) -> None:
    manager_key = f"test-rollback-{uuid4().hex[:8]}"
    generation = "rollback-test-device:inode"
    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)
    raw = _alert_line("rollback-alert")
    parse_result = parse_json_lines(raw, start_offset=0)
    broken_result = replace(parse_result, next_offset=-1)

    with m07_environment.factory() as session, pytest.raises(IntegrityError):
        persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=0,
            source_generation=generation,
            file_size=len(raw),
            parse_result=broken_result,
            gap_detected=False,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None and checkpoint.byte_offset == 0
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 0
        alert_ids = select(SecurityAlert.id).where(SecurityAlert.manager_key == manager_key)
        assert session.scalar(select(func.count()).select_from(Incident).where(Incident.auto_alert_id.in_(alert_ids))) == 0


def test_collector_worker_skips_old_history_then_ingests_incremental_data(m07_environment: M07Environment) -> None:
    manager_key = f"worker-fixture-{uuid4().hex[:8]}"
    old_history_size = 4096
    new_event = _alert_line("worker-incremental-alert", level=3)
    source = _FixtureAlertSource(old_history_size, new_event)
    agent_api = _FixtureAgentAPI()
    source_factory_calls = 0

    def source_factory(_settings: WazuhSettings) -> _FixtureAlertSource:
        nonlocal source_factory_calls
        source_factory_calls += 1
        return source

    worker = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=source_factory,
        api_factory=lambda _settings: agent_api,
        interval_seconds=2,
        agent_sync_seconds=10,
    )

    assert worker.run_once() == {"alerts": 0, "quarantined": 0, "incidents": 0, "initialized": 1}
    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.byte_offset == old_history_size
        assert checkpoint.initial_history_skipped is True
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 0

    result = worker.run_once()
    assert result == {"alerts": 1, "quarantined": 0, "incidents": 0}
    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        agent = session.scalar(select(SecurityAgent).where(SecurityAgent.manager_key == manager_key))
        assert checkpoint is not None and checkpoint.byte_offset == old_history_size + len(new_event)
        assert checkpoint.initial_history_skipped is True
        assert agent is not None and agent.external_id == "009" and agent.status == "active"
        assert session.scalar(select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)) == 1
    assert agent_api.calls == 1
    assert source_factory_calls == 1
    worker.close()
    assert source.close_calls == 1


def test_collector_records_source_failure_before_first_success_and_recovers_checkpoint(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"worker-recovery-{uuid4().hex[:8]}"
    source = _FixtureAlertSource(128, fail_first=True)
    source_factory_calls = 0

    def source_factory(_settings: WazuhSettings) -> _FixtureAlertSource:
        nonlocal source_factory_calls
        source_factory_calls += 1
        return source

    worker = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=source_factory,
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )

    with pytest.raises(WazuhSourceError):
        worker.run_once()
    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation is None
        assert checkpoint.source_status == "degraded"
        assert checkpoint.error_code == "source_unavailable"

    assert worker.run_once()["initialized"] == 1
    assert source_factory_calls == 2
    assert source.close_calls == 1
    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == source.generation
        assert checkpoint.source_status == "healthy"
        assert checkpoint.error_code is None
        assert checkpoint.initial_history_skipped is True


def test_operator_cursor_baseline_skips_existing_history_only_from_missing_sentinel(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"cursor-baseline-{uuid4().hex[:8]}"
    generation = "sftp-v3:first-line-sha256:" + "a" * 64
    file_size = 6_000_000
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=MISSING_ALERT_SOURCE_GENERATION,
                byte_offset=0,
                observed_file_size=0,
                source_status="healthy",
            )
        )
        session.commit()
        assert initialize_checkpoint_skipping_existing_history(
            session, manager_key=manager_key, source_generation=generation, file_size=file_size
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == file_size
        assert checkpoint.observed_file_size == file_size
        assert checkpoint.initial_history_skipped is True
        assert checkpoint.gap_detected is False
        assert not initialize_checkpoint_skipping_existing_history(
            session, manager_key=manager_key, source_generation=generation, file_size=file_size
        )


def test_operator_cursor_baseline_recovers_degraded_missing_source_checkpoint(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"cursor-unavailable-{uuid4().hex[:8]}"
    generation = "sftp-v3:first-line-sha256:" + "d" * 64
    file_size = 2_641_640
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=MISSING_ALERT_SOURCE_GENERATION,
                byte_offset=0,
                observed_file_size=0,
                source_status="degraded",
                error_code="source_unavailable",
            )
        )
        session.commit()
        assert initialize_checkpoint_skipping_existing_history(
            session, manager_key=manager_key, source_generation=generation, file_size=file_size
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == file_size
        assert checkpoint.observed_file_size == file_size
        assert checkpoint.source_status == "healthy"
        assert checkpoint.error_code is None
        assert checkpoint.initial_history_skipped is True


@pytest.mark.parametrize(
    ("source_status", "error_code"),
    [("degraded", "authentication_failed"), ("healthy", "source_unavailable"), ("unknown", None)],
)
def test_operator_cursor_baseline_rejects_other_checkpoint_health_states(
    m07_environment: M07Environment,
    source_status: str,
    error_code: str | None,
) -> None:
    manager_key = f"cursor-reject-state-{uuid4().hex[:8]}"
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=MISSING_ALERT_SOURCE_GENERATION,
                byte_offset=0,
                observed_file_size=0,
                source_status=source_status,
                error_code=error_code,
            )
        )
        session.commit()
        assert not initialize_checkpoint_skipping_existing_history(
            session,
            manager_key=manager_key,
            source_generation="sftp-v3:first-line-sha256:" + "e" * 64,
            file_size=2_641_640,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == MISSING_ALERT_SOURCE_GENERATION
        assert checkpoint.byte_offset == 0
        assert checkpoint.error_code == error_code


def test_operator_cursor_baseline_refuses_existing_quarantine(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"cursor-baseline-quarantine-{uuid4().hex[:8]}"
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=MISSING_ALERT_SOURCE_GENERATION,
                byte_offset=0,
                observed_file_size=0,
                source_status="healthy",
            )
        )
        session.add(
            SecurityQuarantine(
                manager_key=manager_key,
                source_generation="fixture-generation",
                offset_start=0,
                offset_end=12,
                digest_sha256="b" * 64,
                reason="invalid_json",
            )
        )
        session.commit()
        assert not initialize_checkpoint_skipping_existing_history(
            session,
            manager_key=manager_key,
            source_generation="sftp-v3:first-line-sha256:" + "c" * 64,
            file_size=12,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == MISSING_ALERT_SOURCE_GENERATION
        assert checkpoint.byte_offset == 0


def test_operator_cursor_baseline_uses_collector_singleton_lock(m07_environment: M07Environment) -> None:
    owner = m07_environment.runtime_engine.connect()
    assert owner.execute(text("SELECT pg_try_advisory_lock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY}).scalar_one() is True
    owner.commit()
    try:
        assert acquire_collector_lock(m07_environment.runtime_engine) is None
    finally:
        owner.execute(text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY})
        owner.commit()
        owner.close()

    acquired = acquire_collector_lock(m07_environment.runtime_engine)
    assert acquired is not None
    release_collector_lock(acquired)


def test_operator_gap_rebaseline_preserves_existing_alerts_and_quarantine(m07_environment: M07Environment) -> None:
    manager_key = f"gap-rebaseline-{uuid4().hex[:8]}"
    previous_generation = "sftp-v3:first-line-sha256:" + "a" * 64
    current_generation = "sftp-v3:first-line-sha256:" + "b" * 64
    raw = _alert_line("preserve-existing-alert", level=3)
    quarantine_digest = "c" * 64

    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(session, manager_key, previous_generation, 0, 0, False)
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=previous_generation,
            expected_offset=0,
            source_generation=previous_generation,
            file_size=len(raw),
            parse_result=parse_json_lines(raw, start_offset=0),
            gap_detected=False,
        )
        assert result["alerts"] == 1
        session.add(
            SecurityQuarantine(
                manager_key=manager_key,
                source_generation=previous_generation,
                offset_start=len(raw),
                offset_end=len(raw) + 3,
                digest_sha256=quarantine_digest,
                reason="invalid_json",
            )
        )
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        old_offset = checkpoint.byte_offset
        checkpoint.source_status = "gap"
        checkpoint.error_code = "source_gap"
        checkpoint.gap_detected = True
        checkpoint.initial_history_skipped = True
        checkpoint.observed_file_size = len(raw) + 3
        session.commit()

    new_eof = 7_500_416
    with m07_environment.factory() as session:
        assert rebaseline_gap_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=previous_generation,
            expected_offset=old_offset,
            source_generation=current_generation,
            file_size=new_eof,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == current_generation
        assert checkpoint.byte_offset == new_eof
        assert checkpoint.observed_file_size == new_eof
        assert checkpoint.source_status == "healthy"
        assert checkpoint.error_code is None
        assert checkpoint.gap_detected is False
        assert checkpoint.initial_history_skipped is True
        assert session.scalar(
            select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)
        ) == 1
        quarantine = session.scalar(
            select(SecurityQuarantine).where(SecurityQuarantine.manager_key == manager_key)
        )
        assert quarantine is not None and quarantine.digest_sha256 == quarantine_digest


def test_operator_gap_rebaseline_rejects_stale_or_partial_checkpoint(m07_environment: M07Environment) -> None:
    manager_key = f"gap-rebaseline-guard-{uuid4().hex[:8]}"
    generation = "sftp-v3:first-line-sha256:" + "d" * 64
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=generation,
                byte_offset=1234,
                observed_file_size=5678,
                source_status="gap",
                error_code="source_gap",
                gap_detected=True,
                initial_history_skipped=True,
                pending_line_start=1200,
                pending_line_bytes=34,
                pending_line_digest="e" * 64,
            )
        )
        session.commit()

    with m07_environment.factory() as session:
        assert not rebaseline_gap_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=1233,
            source_generation="sftp-v3:first-line-sha256:" + "f" * 64,
            file_size=9000,
        )

    with m07_environment.factory() as session:
        assert not rebaseline_gap_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=1234,
            source_generation="sftp-v3:first-line-sha256:" + "f" * 64,
            file_size=9000,
        )
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == 1234
        assert checkpoint.gap_detected is True
        assert checkpoint.pending_line_bytes == 34


def test_operator_unavailable_rebaseline_preserves_alerts_and_quarantine(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"unavailable-rebaseline-{uuid4().hex[:8]}"
    previous_generation = "sftp-v3:first-line-sha256:" + "a" * 64
    current_generation = "sftp-v3:first-line-sha256:" + "b" * 64
    raw = _alert_line("preserve-before-source-outage", level=5)

    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(session, manager_key, previous_generation, 0, 0, False)
        result = persist_collector_batch(
            session,
            manager_key=manager_key,
            expected_generation=previous_generation,
            expected_offset=0,
            source_generation=previous_generation,
            file_size=len(raw),
            parse_result=parse_json_lines(raw, start_offset=0),
            gap_detected=False,
        )
        assert result["alerts"] == 1
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        expected_offset = checkpoint.byte_offset
        expected_observed_size = checkpoint.observed_file_size
        assert expected_observed_size is not None
        checkpoint.source_status = "degraded"
        checkpoint.error_code = "source_unavailable"
        checkpoint.gap_detected = False
        checkpoint.initial_history_skipped = True
        session.add(
            SecurityQuarantine(
                manager_key=manager_key,
                source_generation=previous_generation,
                offset_start=len(raw),
                offset_end=len(raw) + 3,
                digest_sha256="c" * 64,
                reason="invalid_json",
            )
        )
        session.commit()

    new_eof = 9_000_000
    with m07_environment.factory() as session:
        assert rebaseline_unavailable_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=previous_generation,
            expected_offset=expected_offset,
            expected_observed_file_size=expected_observed_size,
            expected_alert_count=1,
            expected_quarantine_count=1,
            source_generation=current_generation,
            file_size=new_eof,
        )

    with m07_environment.factory() as session:
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == current_generation
        assert checkpoint.byte_offset == new_eof
        assert checkpoint.observed_file_size == new_eof
        assert checkpoint.source_status == "healthy"
        assert checkpoint.error_code is None
        assert checkpoint.gap_detected is False
        assert checkpoint.initial_history_skipped is True
        assert session.scalar(
            select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)
        ) == 1
        quarantine = session.scalar(
            select(SecurityQuarantine).where(SecurityQuarantine.manager_key == manager_key)
        )
        assert quarantine is not None
        assert quarantine.digest_sha256 == "c" * 64


def test_operator_unavailable_rebaseline_rejects_changed_counts_or_checkpoint(
    m07_environment: M07Environment,
) -> None:
    manager_key = f"unavailable-rebaseline-guard-{uuid4().hex[:8]}"
    generation = "sftp-v3:first-line-sha256:" + "d" * 64
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=generation,
                byte_offset=1234,
                observed_file_size=1234,
                source_status="degraded",
                error_code="source_unavailable",
                gap_detected=False,
                initial_history_skipped=True,
            )
        )
        session.commit()

    with m07_environment.factory() as session:
        assert not rebaseline_unavailable_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=1234,
            expected_observed_file_size=1234,
            expected_alert_count=1,
            expected_quarantine_count=0,
            source_generation="sftp-v3:first-line-sha256:" + "e" * 64,
            file_size=9000,
        )

    with m07_environment.factory() as session:
        assert not rebaseline_unavailable_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=1233,
            expected_observed_file_size=1234,
            expected_alert_count=0,
            expected_quarantine_count=0,
            source_generation="sftp-v3:first-line-sha256:" + "e" * 64,
            file_size=9000,
        )
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == 1234
        assert checkpoint.source_status == "degraded"


@pytest.mark.parametrize(
    ("status", "error_code", "gap", "pending_start", "pending_bytes", "pending_digest"),
    [
        ("healthy", None, False, None, 0, None),
        ("gap", "source_gap", True, None, 0, None),
        ("degraded", "source_unavailable", False, 1200, 34, "f" * 64),
    ],
)
def test_operator_unavailable_rebaseline_rejects_unsupported_or_partial_state(
    m07_environment: M07Environment,
    status: str,
    error_code: str | None,
    gap: bool,
    pending_start: int | None,
    pending_bytes: int,
    pending_digest: str | None,
) -> None:
    manager_key = f"unavailable-state-guard-{uuid4().hex[:8]}"
    generation = "sftp-v3:first-line-sha256:" + "f" * 64
    with m07_environment.factory() as session:
        session.add(
            SecurityCheckpoint(
                manager_key=manager_key,
                source_generation=generation,
                byte_offset=1234,
                observed_file_size=1234,
                source_status=status,
                error_code=error_code,
                gap_detected=gap,
                initial_history_skipped=True,
                pending_line_start=pending_start,
                pending_line_bytes=pending_bytes,
                pending_line_digest=pending_digest,
            )
        )
        session.commit()

    with m07_environment.factory() as session:
        assert not rebaseline_unavailable_checkpoint_at_eof(
            session,
            manager_key=manager_key,
            expected_generation=generation,
            expected_offset=1234,
            expected_observed_file_size=1234,
            expected_alert_count=0,
            expected_quarantine_count=0,
            source_generation="sftp-v3:first-line-sha256:" + "a" * 64,
            file_size=9000,
        )
        checkpoint = session.get(SecurityCheckpoint, manager_key)
        assert checkpoint is not None
        assert checkpoint.source_generation == generation
        assert checkpoint.byte_offset == 1234
        assert checkpoint.source_status == status
        assert checkpoint.error_code == error_code


def test_operator_gap_rebaseline_requires_two_stable_metadata_only_reads() -> None:
    generation = "sftp-v3:first-line-sha256:" + "a" * 64

    class StableSource:
        def __init__(self, sizes: list[int]) -> None:
            self.sizes = iter(sizes)

        def read(self, source_generation: str | None, byte_offset: int) -> SourceRead:
            assert source_generation is None and byte_offset == 0
            size = next(self.sizes)
            return SourceRead(b"", generation, size, size, initial_history_skipped=True)

    result = _read_stable_eof(StableSource([9000, 9000]))
    assert result.source_generation == generation
    assert result.start_offset == result.file_size == 9000

    with pytest.raises(RuntimeError, match="source_not_stable"):
        _read_stable_eof(StableSource([9000, 9001]))


def test_collector_advisory_lock_allows_only_one_worker_instance(m07_environment: M07Environment) -> None:
    manager_key = f"singleton-worker-{uuid4().hex[:8]}"
    first = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=lambda _settings: _FixtureAlertSource(0),
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )
    second = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=lambda _settings: _FixtureAlertSource(0),
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )
    first_lock = first._acquire_singleton_lock()
    assert first_lock is not None
    try:
        assert second._acquire_singleton_lock() is None
    finally:
        first._release_singleton_lock(first_lock)

    second_lock = second._acquire_singleton_lock()
    assert second_lock is not None
    second._release_singleton_lock(second_lock)


def test_collector_slow_source_read_does_not_block_event_loop(
    m07_environment: M07Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    manager_key = f"slow-source-worker-{uuid4().hex[:8]}"
    worker = SecurityCollectorWorker(
        m07_environment.factory,
        settings_factory=lambda: _worker_settings(manager_key),
        source_factory=lambda _settings: _FixtureAlertSource(0),
        api_factory=lambda _settings: _FixtureAgentAPI(),
        interval_seconds=2,
        agent_sync_seconds=10,
    )
    read_started = Event()
    allow_read_to_finish = Event()

    def slow_read_iteration() -> dict[str, int]:
        read_started.set()
        assert allow_read_to_finish.wait(timeout=3)
        return {"alerts": 0, "quarantined": 0, "incidents": 0}

    monkeypatch.setattr(worker, "run_once", slow_read_iteration)

    async def verify_loop_remains_responsive() -> None:
        stop = asyncio.Event()
        task = asyncio.create_task(worker.serve(stop))
        assert await asyncio.to_thread(read_started.wait, 2)
        await asyncio.wait_for(asyncio.sleep(0), timeout=0.2)
        stop.set()
        allow_read_to_finish.set()
        await asyncio.wait_for(task, timeout=3)

    asyncio.run(verify_loop_remains_responsive())


def test_incident_transitions_require_resolution_and_reopen_reason(m07_environment: M07Environment) -> None:
    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        incident = create_incident(
            session,
            admin,
            {"title": f"isolated incident {uuid4().hex[:8]}", "priority": "high"},
            "incident-create-test",
        )
        incident_id = incident.id
        with pytest.raises(SecurityOperationError, match="Transition from open to closed"):
            transition_incident(session, admin, incident_id, "closed", None, None, "invalid-transition")
        transition_incident(session, admin, incident_id, "investigating", None, None, "valid-investigating")
        with pytest.raises(SecurityOperationError, match="A resolution is required"):
            transition_incident(session, admin, incident_id, "resolved", None, None, "resolution-required")
        transition_incident(session, admin, incident_id, "resolved", "The isolated test condition was reviewed.", None, "valid-resolve")
        transition_incident(session, admin, incident_id, "closed", None, None, "valid-close")
        with pytest.raises(SecurityOperationError, match="A reason is required to reopen"):
            transition_incident(session, admin, incident_id, "open", None, None, "reopen-reason-required")
        reopened = transition_incident(session, admin, incident_id, "open", None, "Reopened for isolated test", "valid-reopen")
        comment = add_incident_comment(session, admin, incident_id, "Reviewed in isolated test", "comment-test")
        assert reopened.status == "open"
        assert comment.id > 0
        history = session.scalars(select(IncidentHistory).where(IncidentHistory.incident_id == incident_id)).all()
        assert any(item.details_json == {"comment_id": comment.id} for item in history)
        assert {"invalid_transition", "resolution_required", "reopen_reason_required"} <= {
            item.details_json.get("reason")
            for item in session.scalars(
                select(AuditLog).where(AuditLog.entity_type == "incident", AuditLog.entity_id == str(incident_id))
            ).all()
            if isinstance(item.details_json, dict)
        }


def test_security_api_enforces_rbac_and_never_returns_raw_evidence(m07_environment: M07Environment) -> None:
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    status = m07_environment.client.get("/api/v1/security/status")
    assert status.status_code == 200
    assert status.json()["configuration_status"] == "not_configured"
    assert status.json()["source_status"] == "not_configured"
    assert m07_environment.client.get("/api/v1/security/alerts").status_code == 200
    created = m07_environment.client.post(
        "/api/v1/policies",
        headers=admin_headers,
        json={"name": f"api-policy-{uuid4().hex[:8]}", "min_rule_level": 7, "auto_incident": False},
    )
    assert created.status_code == 201, created.text
    assert m07_environment.client.get("/api/v1/policies").status_code == 200
    assert m07_environment.client.get("/api/v1/incidents").status_code == 200

    with m07_environment.factory.begin() as session:
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer_role is not None
        viewer = User(
            username=f"m07-viewer-{uuid4().hex[:8]}",
            password_hash=hash_password("m07-read-only-password"),
            display_name="M07 Viewer",
            role_id=viewer_role.id,
            active=True,
        )
        session.add(viewer)
        username = viewer.username
    viewer_headers = _login(m07_environment, username, "m07-read-only-password")
    assert m07_environment.client.get("/api/v1/security/status", headers=viewer_headers).status_code == 200
    assert m07_environment.client.get("/api/v1/security/agents", headers=viewer_headers).status_code == 200
    assert m07_environment.client.get("/api/v1/security/alerts", headers=viewer_headers).status_code == 403
    assert m07_environment.client.get("/api/v1/policies", headers=viewer_headers).status_code == 403
    viewer_incidents = m07_environment.client.get("/api/v1/incidents", headers=viewer_headers)
    assert viewer_incidents.status_code == 200
    assert all(
        set(item) == {"id", "title", "priority", "status", "created_at", "updated_at"}
        for item in viewer_incidents.json()["items"]
    )

    admin_headers = _login(m07_environment, m07_environment.admin_username)

    with m07_environment.factory.begin() as session:
        alert = SecurityAlert(
            manager_key="isolated-fixture",
            external_id=f"api-alert-{uuid4().hex[:8]}",
            agent_external_id=None,
            rule_id="fixture-rule",
            rule_level=3,
            severity="low",
            description="Isolated test record",
            raw_json={"test_fixture": True, "description": "must not be returned by API"},
            raw_sha256="a" * 64,
            source_generation="fixture-generation",
            source_offset_start=0,
            source_offset_end=1,
        )
        session.add(alert)
        session.flush()
        alert_id = alert.id
    response = m07_environment.client.get("/api/v1/security/alerts?page_size=100", headers=admin_headers)
    assert response.status_code == 200, response.text
    item = next(item for item in response.json()["items"] if item["id"] == alert_id)
    assert "raw_json" not in item
    detail = m07_environment.client.get(f"/api/v1/security/alerts/{alert_id}", headers=admin_headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == alert_id
    assert detail.json()["description"] == "Isolated test record"
    assert "raw_json" not in detail.json()
    assert "raw_sha256" not in detail.json()
    missing_detail = m07_environment.client.get("/api/v1/security/alerts/2147483647", headers=admin_headers)
    assert missing_detail.status_code == 404
    assert missing_detail.json()["code"] == "not_found"
    viewer_headers = _login(m07_environment, username, "m07-read-only-password")
    assert m07_environment.client.get(f"/api/v1/security/alerts/{alert_id}", headers=viewer_headers).status_code == 403


def test_security_alert_filters_match_allowlisted_fields_and_reject_invalid_ranges(
    m07_environment: M07Environment,
) -> None:
    headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex[:10]
    manager_key = f"filter-fixture-{suffix}"
    event_one = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
    event_two = datetime(2026, 1, 2, 10, 0, tzinfo=UTC)

    with m07_environment.factory.begin() as session:
        first_agent = SecurityAgent(
            manager_key=manager_key,
            external_id=f"agent-1-{suffix}",
            name="Filter fixture agent one",
            status="active",
        )
        second_agent = SecurityAgent(
            manager_key=manager_key,
            external_id=f"agent-2-{suffix}",
            name="Filter fixture agent two",
            status="active",
        )
        category_agent = SecurityAgent(
            manager_key=manager_key,
            external_id=f"category-agent-{suffix}",
            name="Classification fixture agent",
            status="active",
        )
        session.add_all((first_agent, second_agent, category_agent))
        session.flush()

        def alert(
            external_id: str,
            *,
            agent: SecurityAgent,
            rule_id: str,
            severity: str,
            source_ip: str,
            event_at: datetime | None,
            triage_status: str,
            raw_json: dict | None = None,
        ) -> SecurityAlert:
            return SecurityAlert(
                manager_key=manager_key,
                external_id=external_id,
                agent_id=agent.id,
                agent_external_id=agent.external_id,
                agent_name=agent.name,
                rule_id=rule_id,
                rule_level=7,
                severity=severity,
                description="Isolated alert filter test record",
                source_ip=source_ip,
                event_at=event_at,
                triage_status=triage_status,
                raw_json=raw_json if raw_json is not None else {"test_fixture": True},
                raw_sha256="c" * 64,
                source_generation="filter-fixture-generation",
                source_offset_start=0,
                source_offset_end=1,
            )

        rows = [
            alert(
                f"filter-alert-1-{suffix}",
                agent=first_agent,
                rule_id=f"rule-1-{suffix}",
                severity="high",
                source_ip="192.0.2.11",
                event_at=event_one,
                triage_status="open",
            ),
            alert(
                f"filter-alert-2-{suffix}",
                agent=second_agent,
                rule_id=f"rule-2-{suffix}",
                severity="medium",
                source_ip="192.0.2.12",
                event_at=event_two,
                triage_status="acknowledged",
            ),
            alert(
                f"filter-alert-3-{suffix}",
                agent=first_agent,
                rule_id=f"rule-3-{suffix}",
                severity="critical",
                source_ip="2001:db8::11",
                event_at=None,
                triage_status="false_positive",
            ),
        ]
        category_rows = [
            alert(
                f"category-status-{suffix}", agent=category_agent, rule_id="502", severity="low",
                source_ip="192.0.2.21", event_at=event_one, triage_status="open",
                raw_json={"rule": {"groups": ["ossec"]}},
            ),
            alert(
                f"category-fim-{suffix}", agent=category_agent, rule_id="554", severity="medium",
                source_ip="192.0.2.22", event_at=event_two, triage_status="open",
                raw_json={"rule": {"groups": ["ossec", "syscheck", "syscheck_entry_added"]}},
            ),
            alert(
                f"category-auth-{suffix}", agent=category_agent, rule_id="5715", severity="low",
                source_ip="192.0.2.23", event_at=event_two, triage_status="open",
                raw_json={"rule": {"groups": ["sshd", "authentication_success", "syslog"]}},
            ),
            alert(
                f"category-unknown-{suffix}", agent=category_agent, rule_id="custom-telemetry", severity="unknown",
                source_ip="192.0.2.24", event_at=None, triage_status="open",
                raw_json={"rule": {"groups": ["syslog"]}},
            ),
        ]
        session.add_all([*rows, *category_rows])
        session.flush()
        first_id, second_id, unknown_time_id = (item.id for item in rows)
        first_agent_id = first_agent.id
        second_agent_id = second_agent.id
        category_agent_id = category_agent.id
        category_ids = {item.rule_id: item.id for item in category_rows}

    def result_ids(**params: str | int) -> set[int]:
        response = m07_environment.client.get("/api/v1/security/alerts", headers=headers, params=params)
        assert response.status_code == 200, response.text
        return {item["id"] for item in response.json()["items"]}

    assert result_ids(agent_id=first_agent_id) == {first_id, unknown_time_id}
    assert result_ids(alert_id=first_id) == {first_id}
    assert result_ids(agent_id=second_agent_id) == {second_id}
    assert result_ids(agent_id=first_agent_id, severity="high") == {first_id}
    assert result_ids(rule_id=f"rule-1-{suffix}") == {first_id}
    assert result_ids(agent_id=first_agent_id, source_ip="192.0.2.11") == {first_id}
    assert result_ids(agent_id=second_agent_id, triage_status="acknowledged") == {second_id}
    assert result_ids(agent_id=first_agent_id, status="open") == {first_id}
    assert result_ids(
        agent_id=first_agent_id,
        **{"from": "2026-01-01T10:00:00Z", "to": "2026-01-01T10:00:00Z"},
    ) == {first_id}
    assert result_ids(agent_id=category_agent_id, event_category="system_status") == {category_ids["502"]}
    assert result_ids(agent_id=category_agent_id, event_category="security_event") == {
        category_ids["554"], category_ids["5715"]
    }
    assert result_ids(agent_id=category_agent_id, event_category="unclassified") == {category_ids["custom-telemetry"]}
    status_item_response = m07_environment.client.get(
        "/api/v1/security/alerts", headers=headers, params={"alert_id": category_ids["502"]}
    )
    assert status_item_response.status_code == 200, status_item_response.text
    status_item = status_item_response.json()["items"][0]
    assert status_item["event_category"] == "system_status"
    fim_item_response = m07_environment.client.get(
        "/api/v1/security/alerts", headers=headers, params={"alert_id": category_ids["554"]}
    )
    assert fim_item_response.status_code == 200, fim_item_response.text
    assert fim_item_response.json()["items"][0]["event_category"] == "security_event"
    auth_item_response = m07_environment.client.get(
        "/api/v1/security/alerts", headers=headers, params={"alert_id": category_ids["5715"]}
    )
    assert auth_item_response.status_code == 200, auth_item_response.text
    assert auth_item_response.json()["items"][0]["event_category"] == "security_event"
    assert result_ids(
        agent_id=first_agent_id,
        severity="high",
        rule_id=f"rule-1-{suffix}",
        source_ip="192.0.2.11",
        **{"from": "2026-01-01T10:00:00Z", "to": "2026-01-01T10:00:00Z", "triage_status": "open"},
    ) == {first_id}

    invalid_queries = (
        {"alert_id": "0"},
        {"agent_id": "0"},
        {"rule_id": "   "},
        {"source_ip": "not-an-ip"},
        {"from": "2026-01-01T10:00:00", "to": "2026-01-02T10:00:00Z"},
        {"from": "2026-01-03T10:00:00Z", "to": "2026-01-02T10:00:00Z"},
        {"status": "open", "triage_status": "acknowledged"},
        {"event_category": "security_unknown"},
    )
    for query in invalid_queries:
        response = m07_environment.client.get("/api/v1/security/alerts", headers=headers, params=query)
        assert response.status_code == 422, (query, response.text)


def test_security_alert_triage_locks_nullable_join_only_and_writes_audit(
    m07_environment: M07Environment,
) -> None:
    headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex
    with m07_environment.factory.begin() as session:
        alert = SecurityAlert(
            manager_key="triage-regression",
            external_id=f"triage-{suffix}",
            agent_id=None,
            agent_external_id=None,
            agent_name=None,
            rule_id="554",
            rule_level=5,
            severity="medium",
            description="Isolated PostgreSQL triage regression record",
            raw_json={"rule": {"id": "554", "level": 5, "groups": ["syscheck"]}},
            raw_sha256="d" * 64,
            source_generation="triage-regression-generation",
            source_offset_start=0,
            source_offset_end=1,
        )
        session.add(alert)
        session.flush()
        alert_id = alert.id

    response = m07_environment.client.post(
        f"/api/v1/security/alerts/{alert_id}/triage",
        headers=headers,
        json={"status": "acknowledged"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["triage_status"] == "acknowledged"

    duplicate = m07_environment.client.post(
        f"/api/v1/security/alerts/{alert_id}/triage",
        headers=headers,
        json={"status": "false_positive"},
    )
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.json()["code"] == "already_triaged"

    with m07_environment.factory() as session:
        stored = session.get(SecurityAlert, alert_id)
        assert stored is not None and stored.triage_status == "acknowledged"
        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "security.alert.triage",
                AuditLog.entity_type == "security_alert",
                AuditLog.entity_id == str(alert_id),
                AuditLog.result == "success",
            )
        )
        assert audit is not None


def test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation(m07_environment: M07Environment) -> None:
    m07_environment.client.cookies.clear()
    assert m07_environment.client.get("/api/v1/incidents").status_code == 401
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex[:8]
    external_agent_id = f"007-{suffix}"

    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        analyst_role = session.scalar(select(Role).where(Role.name == "analyst"))
        operator_role = session.scalar(select(Role).where(Role.name == "operator"))
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert admin is not None and analyst_role is not None and operator_role is not None and viewer_role is not None
        analyst = User(
            username=f"m07-analyst-{suffix}",
            password_hash=hash_password("m07-analyst-password"),
            display_name="Isolated Analyst",
            role_id=analyst_role.id,
            active=True,
        )
        viewer = User(
            username=f"m07-viewer-{suffix}",
            password_hash=hash_password("m07-viewer-password"),
            display_name="Isolated Viewer",
            role_id=viewer_role.id,
            active=True,
        )
        operator = User(
            username=f"m07-operator-{suffix}",
            password_hash=hash_password("m07-operator-password"),
            display_name="Isolated Operator",
            role_id=operator_role.id,
            active=True,
        )
        inactive_assignee = User(
            username=f"m07-inactive-analyst-{suffix}",
            password_hash=hash_password("m07-inactive-password"),
            display_name="Inactive Analyst",
            role_id=analyst_role.id,
            active=False,
        )
        asset = Asset(
            name=f"Isolated agent asset {suffix}",
            hostname=f"agent-{suffix}.example.test",
            hostname_normalized=f"agent-{suffix}.example.test",
            asset_type="server",
        )
        session.add_all([analyst, viewer, operator, inactive_assignee, asset])
        session.flush()
        analyst_id = analyst.id
        inactive_assignee_id = inactive_assignee.id
        analyst_name = analyst.username
        asset_id = asset.id
        viewer_name = viewer.username
        operator_name = operator.username

    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        manager_key = f"isolated-manager-{suffix}"
        synced = sync_agents(
            session,
            manager_key,
            [
                AgentObservation(external_agent_id, "old-name", "active", None, "4.14.11"),
                AgentObservation(external_agent_id, "renamed-agent", "active", None, "4.14.11"),
            ],
            actor=admin,
            request_id="m07-agent-sync-test",
        )
        assert synced == 1

    with m07_environment.factory() as session:
        agent = session.scalar(
            select(SecurityAgent).where(
                SecurityAgent.manager_key == manager_key,
                    SecurityAgent.external_id == external_agent_id,
            )
        )
        assert agent is not None and agent.name == "renamed-agent"
        agent_id = agent.id
        refreshed = sync_agents(
            session,
            manager_key,
            [AgentObservation(external_agent_id, "refreshed-agent", "disconnected", None, "4.14.11")],
        )
        assert refreshed == 1
        assert sync_agents(session, manager_key, []) == 0
        other_manager_count = sync_agents(
            session,
            f"different-manager-{suffix}",
            [AgentObservation(external_agent_id, "independent-manager-agent", "disconnected", None, "4.14.11")],
        )
        assert other_manager_count == 1
        same_external_id_count = session.scalar(
            select(func.count()).select_from(SecurityAgent).where(SecurityAgent.external_id == external_agent_id)
        )
        assert same_external_id_count == 2

    mapped = m07_environment.client.patch(
        f"/api/v1/security/agents/{agent_id}/asset",
        headers=admin_headers,
        json={"asset_id": asset_id},
    )
    assert mapped.status_code == 200, mapped.text
    assert mapped.json()["asset_id"] == asset_id
    assert mapped.json()["name"] == "refreshed-agent"
    assert m07_environment.client.patch(
        f"/api/v1/security/agents/{agent_id}/asset",
        headers=admin_headers,
        json={"asset_id": 99999999},
    ).status_code == 404
    viewer_headers = _login(m07_environment, viewer_name, "m07-viewer-password")
    viewer_summary = m07_environment.client.get("/api/v1/incidents", headers=viewer_headers)
    assert viewer_summary.status_code == 200
    assert all(
        set(item) == {"id", "title", "priority", "status", "created_at", "updated_at"}
        for item in viewer_summary.json()["items"]
    )
    assert m07_environment.client.patch(
        f"/api/v1/security/agents/{agent_id}/asset",
        headers=viewer_headers,
        json={"asset_id": None},
    ).status_code == 403
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    assert m07_environment.client.post("/api/v1/security/agents/sync", headers=admin_headers).status_code == 503

    policy_payload = {"name": f"isolated-policy-{suffix}", "min_rule_level": 8, "auto_incident": True}
    policy = m07_environment.client.post("/api/v1/policies", headers=admin_headers, json=policy_payload)
    assert policy.status_code == 201, policy.text
    policy_id = policy.json()["id"]
    with m07_environment.factory() as session:
        policy_audit_count = session.scalar(
            select(func.count()).select_from(AuditLog).where(
                AuditLog.entity_type == "security_policy", AuditLog.entity_id == str(policy_id)
            )
        )
        assert policy_audit_count is not None and policy_audit_count >= 1
    assert m07_environment.client.post("/api/v1/policies", headers=admin_headers, json=policy_payload).status_code == 409
    assert m07_environment.client.post(
        "/api/v1/policies",
        headers=admin_headers,
        json={"name": f"invalid-policy-{suffix}", "min_rule_level": 16},
    ).status_code == 422
    assert m07_environment.client.patch(
        f"/api/v1/policies/{policy_id}", headers=admin_headers, json={"enabled": False}
    ).json()["enabled"] is False
    assert m07_environment.client.patch(
        f"/api/v1/policies/{policy_id}", headers=viewer_headers, json={"enabled": True}
    ).status_code == 403
    analyst_policy_headers = _login(m07_environment, analyst_name, "m07-analyst-password")
    assert m07_environment.client.patch(
        f"/api/v1/policies/{policy_id}", headers=analyst_policy_headers, json={"enabled": True}
    ).status_code == 403
    admin_headers = _login(m07_environment, m07_environment.admin_username)

    with m07_environment.factory.begin() as session:
        alert = SecurityAlert(
            manager_key=manager_key,
            external_id=f"isolated-alert-{suffix}",
            agent_id=agent_id,
            agent_external_id="007",
            agent_name="renamed-agent",
            rule_id="isolated-rule",
            rule_level=10,
            severity="high",
            description="Isolated workflow alert",
            raw_json={"test_fixture": True, "payload_marker": "must-not-be-returned"},
            raw_sha256="b" * 64,
            source_generation="isolated-generation",
            source_offset_start=0,
            source_offset_end=1,
        )
        session.add(alert)
        session.flush()
        alert_id = alert.id

    incident_from_alert = m07_environment.client.post(
        "/api/v1/incidents",
        headers=admin_headers,
        json={"title": f"Incident created from alert {suffix}", "priority": "high", "alert_id": alert_id},
    )
    assert incident_from_alert.status_code == 201, incident_from_alert.text
    incident_from_alert_id = incident_from_alert.json()["id"]
    incident_from_alert_detail = m07_environment.client.get(
        f"/api/v1/incidents/{incident_from_alert_id}", headers=admin_headers
    )
    assert incident_from_alert_detail.status_code == 200, incident_from_alert_detail.text
    assert incident_from_alert_detail.json()["alert_ids"] == [alert_id]
    with m07_environment.factory() as session:
        creation_audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "security.incident.create",
                AuditLog.entity_type == "incident",
                AuditLog.entity_id == str(incident_from_alert_id),
                AuditLog.result == "success",
            )
        )
        assert creation_audit is not None

    unlinked = m07_environment.client.patch(
        f"/api/v1/security/agents/{agent_id}/asset",
        headers=admin_headers,
        json={"asset_id": None},
    )
    assert unlinked.status_code == 200 and unlinked.json()["asset_id"] is None
    with m07_environment.factory() as session:
        retained_agent = session.get(SecurityAgent, agent_id)
        retained_alert = session.get(SecurityAlert, alert_id)
        assert retained_agent is not None and retained_agent.name == "refreshed-agent"
        assert retained_alert is not None and retained_alert.agent_id == agent_id

    operator_headers = _login(m07_environment, operator_name, "m07-operator-password")
    assert m07_environment.client.post(
        f"/api/v1/security/alerts/{alert_id}/triage",
        headers=operator_headers,
        json={"status": "acknowledged"},
    ).status_code == 403
    assert m07_environment.client.post(
        "/api/v1/incidents",
        headers=operator_headers,
        json={"title": f"Forbidden operator incident {suffix}"},
    ).status_code == 403
    admin_headers = _login(m07_environment, m07_environment.admin_username)

    incident_response = m07_environment.client.post(
        "/api/v1/incidents",
        headers=admin_headers,
        json={"title": f"Isolated incident {suffix}", "priority": "high"},
    )
    assert incident_response.status_code == 201, incident_response.text
    incident_id = incident_response.json()["id"]
    creator_id = incident_response.json()["creator_id"]
    exact_incident = m07_environment.client.get(
        "/api/v1/incidents", headers=admin_headers, params={"incident_id": incident_id}
    )
    assert exact_incident.status_code == 200, exact_incident.text
    assert [item["id"] for item in exact_incident.json()["items"]] == [incident_id]
    assert exact_incident.json()["total"] == 1
    for invalid_id in ("0", "2147483648"):
        invalid_incident = m07_environment.client.get(
            "/api/v1/incidents", headers=admin_headers, params={"incident_id": invalid_id}
        )
        assert invalid_incident.status_code == 422, invalid_incident.text
    analyst_headers = _login(m07_environment, analyst_name, "m07-analyst-password")
    updated = m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}",
        headers=analyst_headers,
        json={"title": f"Updated incident {suffix}", "description": "Reviewed metadata", "priority": "critical"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == f"Updated incident {suffix}"
    assert updated.json()["description"] == "Reviewed metadata"
    assert updated.json()["priority"] == "critical"
    assert updated.json()["creator_id"] == creator_id
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}", headers=analyst_headers, json={"status": "closed"}
    ).status_code == 422
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}", headers=analyst_headers, json={}
    ).status_code == 422
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}",
        headers=analyst_headers,
        json={"title": f"Updated incident {suffix}", "description": "Reviewed metadata", "priority": "critical"},
    ).status_code == 409
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}/assignment",
        headers=analyst_headers,
        json={"assignee_id": analyst_id},
    ).status_code == 200
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}/assignment",
        headers=analyst_headers,
        json={"assignee_id": 99999999},
    ).status_code == 422
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}/assignment",
        headers=analyst_headers,
        json={"assignee_id": inactive_assignee_id},
    ).status_code == 422
    comment_body = "<script>test-marker</script> remains text in the React UI"
    comment = m07_environment.client.post(
        f"/api/v1/incidents/{incident_id}/comments", headers=analyst_headers, json={"body": comment_body}
    )
    assert comment.status_code == 201 and comment.json()["user_id"] > 0
    assert m07_environment.client.post(
        f"/api/v1/incidents/{incident_id}/alerts", headers=analyst_headers, json={"alert_id": alert_id}
    ).status_code == 204
    assert m07_environment.client.post(
        f"/api/v1/incidents/{incident_id}/alerts", headers=analyst_headers, json={"alert_id": alert_id}
    ).status_code == 409
    assert m07_environment.client.post(
        f"/api/v1/incidents/{incident_id}/alerts", headers=analyst_headers, json={"alert_id": 99999999}
    ).status_code == 404
    assert m07_environment.client.post(
        f"/api/v1/incidents/{incident_id}/transition",
        headers=analyst_headers,
        json={"to_status": "closed"},
    ).status_code == 409
    for target, data, expected in (
        ("investigating", {}, 200),
        ("resolved", {}, 422),
        ("resolved", {"resolution": "Isolated workflow reviewed"}, 200),
        ("closed", {}, 200),
        ("open", {}, 422),
        ("open", {"reason": "Reopened for regression verification"}, 200),
    ):
        response = m07_environment.client.post(
            f"/api/v1/incidents/{incident_id}/transition",
            headers=analyst_headers,
            json={"to_status": target, **data},
        )
        assert response.status_code == expected, response.text

    detail = m07_environment.client.get(f"/api/v1/incidents/{incident_id}", headers=analyst_headers)
    assert detail.status_code == 200
    assert detail.json()["status"] == "open"
    assert detail.json()["title"] == f"Updated incident {suffix}"
    assert detail.json()["assignee_id"] == analyst_id
    assert detail.json()["alert_ids"] == [alert_id]
    linked_alert_filter = m07_environment.client.get(
        "/api/v1/security/alerts", headers=analyst_headers, params={"alert_id": alert_id}
    )
    assert linked_alert_filter.status_code == 200
    assert [item["id"] for item in linked_alert_filter.json()["items"]] == [alert_id]
    assert any(
        item["actor_id"] == analyst_id
        and datetime.fromisoformat(item["created_at"]).tzinfo is not None
        and datetime.fromisoformat(item["created_at"]).utcoffset() is not None
        for item in detail.json()["history"]
    )
    assert any(item["body"] == comment_body for item in detail.json()["comments"])
    assert len(detail.json()["history"]) >= 8

    # Recreate the app and client against the same disposable PostgreSQL schema.
    # This verifies persisted incident state across an application restart without
    # touching the owner's live cyberlab database.
    restarted_application = create_app()

    def restarted_session():
        with m07_environment.factory() as session:
            yield session

    restarted_application.dependency_overrides[get_session] = restarted_session
    with TestClient(restarted_application) as restarted_client:
        login_limiter.clear("testclient:ip")
        login_limiter.clear(f"testclient:account:{analyst_name}")
        restarted_login = restarted_client.post(
            "/api/v1/auth/login",
            headers={"Origin": "http://127.0.0.1:5173"},
            json={"username": analyst_name, "password": "m07-analyst-password"},
        )
        assert restarted_login.status_code == 200, restarted_login.text
        restarted_headers = {
            "Origin": "http://127.0.0.1:5173",
            "X-CSRF-Token": restarted_login.json()["csrf_token"],
        }
        persisted_after_restart = restarted_client.get(
            f"/api/v1/incidents/{incident_id}", headers=restarted_headers
        )
        assert persisted_after_restart.status_code == 200, persisted_after_restart.text
        restarted_incident = persisted_after_restart.json()
        assert restarted_incident["title"] == f"Updated incident {suffix}"
        assert restarted_incident["description"] == "Reviewed metadata"
        assert restarted_incident["priority"] == "critical"
        assert restarted_incident["status"] == "open"
        assert restarted_incident["assignee_id"] == analyst_id
        assert restarted_incident["alert_ids"] == [alert_id]
        assert any(item["body"] == comment_body for item in restarted_incident["comments"])

    viewer_headers = _login(m07_environment, viewer_name, "m07-viewer-password")
    viewer_summary = m07_environment.client.get("/api/v1/incidents", headers=viewer_headers)
    assert viewer_summary.status_code == 200
    assert viewer_summary.json()["items"]
    assert set(viewer_summary.json()["items"][0]) == {
        "id", "title", "priority", "status", "created_at", "updated_at"
    }
    viewer_exact_incident = m07_environment.client.get(
        "/api/v1/incidents", headers=viewer_headers, params={"incident_id": incident_id}
    )
    assert viewer_exact_incident.status_code == 200, viewer_exact_incident.text
    assert [item["id"] for item in viewer_exact_incident.json()["items"]] == [incident_id]
    assert set(viewer_exact_incident.json()["items"][0]) == {
        "id", "title", "priority", "status", "created_at", "updated_at"
    }
    assert m07_environment.client.get(
        "/api/v1/incidents", headers=viewer_headers, params={"incident_id": "2147483648"}
    ).status_code == 422
    assert m07_environment.client.get(f"/api/v1/incidents/{incident_id}", headers=viewer_headers).status_code == 403
    assert m07_environment.client.patch(
        f"/api/v1/incidents/{incident_id}", headers=viewer_headers, json={"title": "Forbidden edit"}
    ).status_code == 403
    assert m07_environment.client.post(
        "/api/v1/incidents", headers=viewer_headers, json={"title": "Forbidden viewer incident"}
    ).status_code == 403

    with m07_environment.factory() as session:
        persisted_alert = session.get(SecurityAlert, alert_id)
        assert persisted_alert is not None
        assert persisted_alert.raw_json["payload_marker"] == "must-not-be-returned"
        history_count = session.scalar(
            select(func.count()).select_from(IncidentHistory).where(IncidentHistory.incident_id == incident_id)
        )
        audit_count = session.scalar(
            select(func.count()).select_from(AuditLog).where(AuditLog.entity_type == "incident", AuditLog.entity_id == str(incident_id))
        )
        assert history_count is not None and history_count >= 8
        assert audit_count is not None and audit_count >= 8


def test_concurrent_incident_link_and_transition_are_serialized(m07_environment: M07Environment) -> None:
    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        incident = create_incident(
            session,
            admin,
            {"title": f"Concurrent isolated incident {uuid4().hex[:8]}", "priority": "medium"},
            "concurrency-test-create",
        )
        incident_id = incident.id
        alert = SecurityAlert(
            manager_key="concurrency-fixture",
            external_id=f"concurrency-alert-{uuid4().hex[:8]}",
            agent_external_id=None,
            rule_id="concurrency-rule",
            rule_level=5,
            severity="medium",
            description="Isolated concurrency test alert",
            raw_json={"test_fixture": True},
            raw_sha256="c" * 64,
            source_generation="concurrency-generation",
            source_offset_start=0,
            source_offset_end=1,
        )
        session.add(alert)
        session.commit()
        alert_id = alert.id

    def concurrently_link(barrier: Barrier) -> str:
        with m07_environment.factory() as session:
            admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
            assert admin is not None
            barrier.wait(timeout=5)
            try:
                link_alert(session, admin, incident_id, alert_id, "concurrency-test-link")
            except SecurityOperationError as exc:
                return exc.code
            return "linked"

    link_barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as executor:
        link_results = list(executor.map(lambda _index: concurrently_link(link_barrier), range(2)))
    assert sorted(link_results) == ["already_linked", "linked"]

    def concurrently_transition(barrier: Barrier) -> str:
        with m07_environment.factory() as session:
            admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
            assert admin is not None
            barrier.wait(timeout=5)
            try:
                transition_incident(session, admin, incident_id, "investigating", None, None, "concurrency-transition")
            except SecurityOperationError as exc:
                return exc.code
            return "transitioned"

    transition_barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as executor:
        transition_results = list(executor.map(lambda _index: concurrently_transition(transition_barrier), range(2)))
    assert sorted(transition_results) == ["invalid_transition", "transitioned"]

    with m07_environment.factory() as session:
        assert session.scalar(
            select(func.count()).select_from(IncidentAlert).where(
                IncidentAlert.incident_id == incident_id,
                IncidentAlert.alert_id == alert_id,
            )
        ) == 1
        assert session.scalar(
            select(func.count()).select_from(IncidentHistory).where(
                IncidentHistory.incident_id == incident_id,
                IncidentHistory.action == "alert_linked",
            )
        ) == 1
        persisted = session.get(Incident, incident_id)
        assert persisted is not None and persisted.status == "investigating"


def test_policy_threshold_boundaries_unknown_level_and_notification_recipients(
    m07_environment: M07Environment,
) -> None:
    suffix = uuid4().hex[:8]
    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        analyst_role = session.scalar(select(Role).where(Role.name == "analyst"))
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert admin is not None and analyst_role is not None and viewer_role is not None
        analyst = User(
            username=f"policy-analyst-{suffix}",
            password_hash=hash_password("policy-analyst-password"),
            display_name="Policy Analyst",
            role_id=analyst_role.id,
            active=True,
        )
        viewer = User(
            username=f"policy-viewer-{suffix}",
            password_hash=hash_password("policy-viewer-password"),
            display_name="Policy Viewer",
            role_id=viewer_role.id,
            active=True,
        )
        session.add_all([analyst, viewer])
        session.flush()
        viewer_id = viewer.id
        expected_recipients = set(
            session.scalars(
                select(User.id)
                .join(Role, User.role_id == Role.id)
                .where(User.active.is_(True), Role.name.in_(["admin", "analyst"]))
            ).all()
        )
        create_policy(
            session,
            admin,
            {"name": f"disabled-{suffix}", "min_rule_level": 0, "enabled": False, "auto_incident": True},
            "policy-boundary-disabled",
        )
        create_policy(
            session,
            admin,
            {"name": f"manual-only-{suffix}", "min_rule_level": 0, "enabled": True, "auto_incident": False},
            "policy-boundary-manual-only",
        )
        create_policy(
            session,
            admin,
            {"name": f"threshold-eight-{suffix}", "min_rule_level": 8, "enabled": True, "auto_incident": True},
            "policy-boundary-eight",
        )
        create_policy(
            session,
            admin,
            {"name": f"threshold-ten-{suffix}", "min_rule_level": 10, "enabled": True, "auto_incident": True},
            "policy-boundary-ten",
        )
        session.commit()

    inserted: dict[int, tuple[int, str]] = {}
    for level in (7, 8, 10, 16):
        manager_key = f"policy-boundary-{suffix}-{level}"
        generation = f"generation-{suffix}-{level}"
        raw = _alert_line(f"policy-boundary-alert-{suffix}-{level}", level=level)
        with m07_environment.factory() as session:
            assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)
        with m07_environment.factory() as session:
            result = persist_collector_batch(
                session,
                manager_key=manager_key,
                expected_generation=generation,
                expected_offset=0,
                source_generation=generation,
                file_size=len(raw),
                parse_result=parse_json_lines(raw, start_offset=0),
                gap_detected=False,
            )
        expected_incidents = 1 if level in (8, 10) else 0
        assert result == {"alerts": 1, "quarantined": 0, "incidents": expected_incidents}
        with m07_environment.factory() as session:
            alert = session.scalar(
                select(SecurityAlert).where(
                    SecurityAlert.manager_key == manager_key,
                    SecurityAlert.external_id == f"policy-boundary-alert-{suffix}-{level}",
                )
            )
            assert alert is not None
            incident = session.scalar(select(Incident).where(Incident.auto_alert_id == alert.id))
            if expected_incidents:
                assert incident is not None
                inserted[level] = (incident.id, generation)
                policy = session.get(SecurityPolicy, incident.trigger_policy_id)
                assert policy is not None
                assert policy.enabled and policy.auto_incident
                assert policy.min_rule_level == (8 if level == 8 else 10)
                notifications = session.scalars(
                    select(Notification).where(Notification.incident_id == incident.id)
                ).all()
                assert {item.user_id for item in notifications} == expected_recipients
                assert all(item.kind == "incident.created" for item in notifications)
            else:
                assert incident is None
                assert session.scalar(
                    select(func.count()).select_from(Notification).where(Notification.alert_id == alert.id)
                ) == 0

    assert set(inserted) == {8, 10}
    with m07_environment.factory() as session:
        assert viewer_id not in expected_recipients
        assert session.scalar(
            select(func.count()).select_from(Notification).where(Notification.user_id == viewer_id)
        ) == 0


def test_security_alert_list_api_latency_sample_is_below_roadmap_goal(
    m07_environment: M07Environment,
) -> None:
    """Measure the isolated PostgreSQL-backed API without making a live-source claim."""
    headers = _login(m07_environment, m07_environment.admin_username)
    sample_seconds: list[float] = []
    for _ in range(30):
        started = perf_counter()
        response = m07_environment.client.get(
            "/api/v1/security/alerts?page=1&page_size=20",
            headers=headers,
        )
        sample_seconds.append(perf_counter() - started)
        assert response.status_code == 200

    ordered = sorted(sample_seconds)
    p95_index = math.ceil(0.95 * len(ordered)) - 1
    p50_ms = ordered[len(ordered) // 2] * 1000
    p95_ms = ordered[p95_index] * 1000
    max_ms = ordered[-1] * 1000
    print(
        "ISOLATED_API_LATENCY endpoint=GET /api/v1/security/alerts "
        f"database=cyberlab_test samples={len(ordered)} p50_ms={p50_ms:.2f} "
        f"p95_ms={p95_ms:.2f} max_ms={max_ms:.2f}"
    )
    assert p95_ms < 2000


def test_notification_api_is_owner_scoped_redacted_idempotent_and_preferences_persist(
    m07_environment: M07Environment,
) -> None:
    m07_environment.client.cookies.clear()
    assert m07_environment.client.get("/api/v1/notifications").status_code == 401
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    baseline = m07_environment.client.get("/api/v1/notifications?page=1&page_size=100", headers=admin_headers)
    assert baseline.status_code == 200
    baseline_total = baseline.json()["total"]
    baseline_unread = baseline.json()["unread_count"]
    suffix = uuid4().hex[:8]
    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert admin is not None and viewer_role is not None
        viewer = User(
            username=f"notification-viewer-{suffix}",
            password_hash=hash_password("notification-viewer-password"),
            display_name="Notification Viewer",
            role_id=viewer_role.id,
            active=True,
        )
        admin_incident = Incident(title="SECRET RAW TITLE", priority="high", status="open", version=1)
        viewer_incident = Incident(title="Viewer fixture incident", priority="low", status="open", version=1)
        session.add_all([viewer, admin_incident, viewer_incident])
        session.flush()
        admin_id, viewer_id = admin.id, viewer.id
        first = Notification(
            user_id=admin_id, incident_id=admin_incident.id, kind="incident.created",
            event_key=f"fixture:admin:{suffix}", payload_json={"title": "SECRET RAW TITLE", "severity": "high"},
        )
        already_read = Notification(
            user_id=admin_id, incident_id=admin_incident.id, kind="incident.updated",
            event_key=f"fixture:admin-read:{suffix}", payload_json={"raw": "never serialize this", "severity": "medium"},
            read_at=datetime.now(UTC),
        )
        other = Notification(
            user_id=viewer_id, incident_id=viewer_incident.id, kind="incident.created",
            event_key=f"fixture:viewer:{suffix}", payload_json={"severity": "low"},
        )
        session.add_all([first, already_read, other])
        session.flush()
        first_id, already_read_id, other_id = first.id, already_read.id, other.id

    response = m07_environment.client.get("/api/v1/notifications?page=1&page_size=100", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == baseline_total + 2 and data["unread_count"] == baseline_unread + 1
    assert {item["id"] for item in data["items"]} >= {first_id, already_read_id}
    assert "SECRET RAW TITLE" not in response.text and "never serialize this" not in response.text
    first_item = next(item for item in data["items"] if item["id"] == first_id)
    assert first_item["message"] == "A security incident is ready for review."
    assert m07_environment.client.post(f"/api/v1/notifications/{other_id}/read", headers=admin_headers).status_code == 404
    first_read = m07_environment.client.post(f"/api/v1/notifications/{first_id}/read", headers=admin_headers)
    second_read = m07_environment.client.post(f"/api/v1/notifications/{first_id}/read", headers=admin_headers)
    assert first_read.status_code == second_read.status_code == 200
    assert first_read.json()["read_at"] == second_read.json()["read_at"]
    before_read_all = m07_environment.client.get("/api/v1/notifications", headers=admin_headers)
    assert before_read_all.status_code == 200
    all_read = m07_environment.client.post("/api/v1/notifications/read-all", headers=admin_headers)
    assert all_read.status_code == 200
    assert all_read.json() == {"marked_read": before_read_all.json()["unread_count"], "unread_count": 0}

    defaults = m07_environment.client.get("/api/v1/notification-preferences", headers=admin_headers)
    assert defaults.status_code == 200 and defaults.json() == {"min_severity": "low", "sound_enabled": False}
    saved = m07_environment.client.patch(
        "/api/v1/notification-preferences", headers=admin_headers,
        json={"min_severity": "high", "sound_enabled": True},
    )
    assert saved.status_code == 200 and saved.json() == {"min_severity": "high", "sound_enabled": True}
    assert m07_environment.client.patch(
        "/api/v1/notification-preferences", headers={"Origin": "http://127.0.0.1:5173"},
        json={"sound_enabled": False},
    ).status_code == 403
    assert m07_environment.client.patch(
        "/api/v1/notification-preferences", headers=admin_headers, json={"min_severity": "critical-ish"}
    ).status_code == 422
    assert m07_environment.client.patch("/api/v1/notification-preferences", headers=admin_headers, json={}).status_code == 422

    with m07_environment.factory.begin() as session:
        boundary = Incident(title="High-water boundary", priority="low", status="open", version=1)
        session.add(boundary)
        session.flush()
        session.add(Notification(
            user_id=admin_id, incident_id=boundary.id, kind="incident.created",
            event_key=f"fixture:after-read-all:{suffix}", payload_json={"severity": "low"},
        ))
    latest = m07_environment.client.get("/api/v1/notifications", headers=admin_headers)
    assert latest.status_code == 200 and latest.json()["unread_count"] == 1

    viewer_headers = _login(m07_environment, f"notification-viewer-{suffix}", "notification-viewer-password")
    viewer_page = m07_environment.client.get("/api/v1/notifications", headers=viewer_headers)
    assert viewer_page.status_code == 200 and viewer_page.json()["total"] == 1
    assert m07_environment.client.post(f"/api/v1/notifications/{first_id}/read", headers=viewer_headers).status_code == 404
    with m07_environment.factory() as session:
        assert session.scalar(
            select(func.count()).select_from(NotificationPreference).where(NotificationPreference.user_id == admin_id)
        ) == 1


def test_notification_websocket_enforces_origin_session_and_revalidation(m07_environment: M07Environment) -> None:
    m07_environment.client.cookies.clear()
    with pytest.raises(WebSocketDisconnect):
        with m07_environment.client.websocket_connect("/ws/events", headers={"Origin": "https://untrusted.invalid"}):
            pass
    with pytest.raises(WebSocketDisconnect):
        with m07_environment.client.websocket_connect("/ws/events", headers={"Origin": "http://127.0.0.1:5173"}):
            pass

    headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex[:8]
    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        incident = Incident(title="Websocket fixture", priority="medium", status="open", version=1)
        session.add(incident)
        session.flush()
        first = Notification(
            user_id=admin.id, incident_id=incident.id, kind="incident.created", event_key=f"ws:first:{suffix}",
            payload_json={"severity": "medium", "title": "must stay private"},
        )
        second = Notification(
            user_id=admin.id, incident_id=incident.id, kind="incident.updated", event_key=f"ws:second:{suffix}",
            payload_json={"severity": "high"},
        )
        session.add_all([first, second])
        session.flush()
        first_id, second_id = first.id, second.id

    token = m07_environment.client.cookies.get("cyberlab_session")
    assert token
    with m07_environment.client.websocket_connect("/ws/events", headers=headers) as websocket:
        with m07_environment.factory() as session:
            notification = session.get(Notification, first_id)
            assert notification is not None
            notification_hub.publish(notification)
        event_payload = websocket.receive_json()
        assert event_payload["type"] == "notification.created"
        assert event_payload["data"]["notification_id"] == first_id
        assert "must stay private" not in str(event_payload)
        with m07_environment.factory.begin() as session:
            auth_session = session.scalar(select(AuthSession).where(AuthSession.token_hash == hash_session_token(token)))
            assert auth_session is not None
            auth_session.revoked_at = datetime.now(UTC)
        with m07_environment.factory() as session:
            notification = session.get(Notification, second_id)
            assert notification is not None
            notification_hub.publish(notification)
        with pytest.raises(WebSocketDisconnect) as disconnected:
            websocket.receive_json()
        assert disconnected.value.code == 4401
    assert notification_hub.connection_count == 0


def test_notification_websocket_ends_auth_read_transactions(m07_environment: M07Environment, monkeypatch: pytest.MonkeyPatch) -> None:
    """A live notification socket must not hold an idle PostgreSQL transaction."""
    from app.realtime import websocket as realtime_websocket

    monkeypatch.setattr(realtime_websocket, "REVALIDATE_SECONDS", 0.01)
    headers = _login(m07_environment, m07_environment.admin_username)

    def idle_read_transactions() -> int:
        with m07_environment.runtime_engine.connect() as connection:
            return int(
                connection.scalar(
                    text(
                        "SELECT count(*) FROM pg_stat_activity "
                        "WHERE application_name='cyberlab-m07-test-runtime' "
                        "AND state='idle in transaction'"
                    )
                )
            )

    with m07_environment.client.websocket_connect("/ws/events", headers=headers) as websocket:
        assert idle_read_transactions() == 0
        heartbeat = websocket.receive_json()
        assert heartbeat["type"] == "heartbeat"
        assert idle_read_transactions() == 0
    assert notification_hub.connection_count == 0


def test_notification_fixture_commit_to_websocket_latency_sample(m07_environment: M07Environment) -> None:
    """Measure isolated fixture delivery without implying a live Wazuh SLA."""
    headers = _login(m07_environment, m07_environment.admin_username)
    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        create_policy(
            session,
            admin,
            {"name": f"notification-latency-{uuid4().hex[:8]}", "min_rule_level": 10, "enabled": True, "auto_incident": True},
            "notification-latency-fixture",
        )

    samples_ms: list[float] = []
    with m07_environment.client.websocket_connect("/ws/events", headers=headers) as websocket:
        for _ in range(10):
            suffix = uuid4().hex[:12]
            manager_key = f"notification-latency-{suffix}"
            generation = f"fixture-generation-{suffix}"
            raw = _alert_line(f"notification-latency-{suffix}", level=10)
            with m07_environment.factory.begin() as session:
                assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)

            started = perf_counter()
            with m07_environment.factory() as session:
                result = persist_collector_batch(
                    session,
                    manager_key=manager_key,
                    expected_generation=generation,
                    expected_offset=0,
                    source_generation=generation,
                    file_size=len(raw),
                    parse_result=parse_json_lines(raw, start_offset=0),
                    gap_detected=False,
                )
            event_payload = websocket.receive_json()
            samples_ms.append((perf_counter() - started) * 1000)

            assert result == {"alerts": 1, "quarantined": 0, "incidents": 1}
            assert event_payload["type"] == "notification.created"
            assert event_payload["data"]["severity"] in {"medium", "high", "critical"}
            with m07_environment.factory() as session:
                notification = session.get(Notification, event_payload["data"]["notification_id"])
                assert notification is not None
                assert notification.event_key == f"incident:{notification.incident_id}:created"
                assert notification.user_id == session.scalar(
                    select(User.id).where(User.username == m07_environment.admin_username)
                )
                assert notification.alert_id is not None

    ordered = sorted(samples_ms)
    p95_ms = ordered[math.ceil(0.95 * len(ordered)) - 1]
    p50_ms = ordered[len(ordered) // 2]
    max_ms = ordered[-1]
    print(
        "ISOLATED_NOTIFICATION_DELIVERY database=cyberlab_test samples=10 "
        f"p50_ms={p50_ms:.2f} p95_ms={p95_ms:.2f} max_ms={max_ms:.2f} "
        "source=fixture; not-live-Wazuh"
    )
    assert p95_ms < 2000


def test_notification_hub_bounds_per_user_connections_and_drops_slow_consumers() -> None:
    async def exercise() -> None:
        hub = NotificationHub()
        loop = asyncio.get_running_loop()
        subscriptions = [hub.subscribe(77, loop) for _ in range(MAX_CONNECTIONS_PER_USER)]
        assert all(item is not None for item in subscriptions)
        assert hub.subscribe(77, loop) is None
        subscription = subscriptions[0]
        assert subscription is not None
        for index in range(40):
            hub.publish(Notification(
                id=index + 1, user_id=77, incident_id=1, kind="incident.created", event_key=f"test:{index}",
                payload_json={"severity": "low"}, created_at=datetime.now(UTC),
            ))
        await asyncio.sleep(0)
        assert subscription.queue.qsize() == 1
        assert await subscription.queue.get() is None
        for item in subscriptions:
            assert item is not None
            hub.unsubscribe(item)
        assert hub.connection_count == 0

    asyncio.run(exercise())


def test_notification_signal_is_not_dispatched_when_collector_transaction_rolls_back(
    m07_environment: M07Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    suffix = uuid4().hex[:8]
    manager_key = f"notification-rollback-{suffix}"
    generation = f"generation-{suffix}"
    raw = _alert_line(f"notification-rollback-alert-{suffix}", level=10)
    with m07_environment.factory() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        assert admin is not None
        create_policy(
            session, admin,
            {"name": f"notification-rollback-policy-{suffix}", "min_rule_level": 0, "enabled": True, "auto_incident": True},
            "notification-rollback-policy",
        )
    with m07_environment.factory() as session:
        assert persist_initial_checkpoint(session, manager_key, generation, 0, 0, False)

    published: list[int | None] = []
    monkeypatch.setattr(notification_hub, "publish", lambda notification: published.append(notification.id))
    with m07_environment.factory() as session:
        @event.listens_for(session, "before_commit", once=True)
        def fail_before_commit(_session):
            raise RuntimeError("isolated rollback sentinel")

        with pytest.raises(RuntimeError, match="isolated rollback sentinel"):
            persist_collector_batch(
                session, manager_key=manager_key, expected_generation=generation, expected_offset=0,
                source_generation=generation, file_size=len(raw), parse_result=parse_json_lines(raw, start_offset=0),
                gap_detected=False,
            )
    assert published == []
    with m07_environment.factory() as session:
        assert session.scalar(
            select(func.count()).select_from(SecurityAlert).where(SecurityAlert.manager_key == manager_key)
        ) == 0


def test_simulation_metadata_api_lifecycle_evidence_and_role_scope(m07_environment: M07Environment) -> None:
    m07_environment.client.cookies.clear()
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex[:8]
    scenario_response = m07_environment.client.post(
        "/api/v1/scenarios", headers=admin_headers,
        json={
            "code": f"isolated-review-{suffix}", "title": "Isolated review",
            "description": "Metadata-only isolated acceptance scenario.",
            "expected_signal": "Verified alert or unknown", "enabled": True,
        },
    )
    assert scenario_response.status_code == 201, scenario_response.text
    scenario_id = scenario_response.json()["id"]
    assert m07_environment.client.post(
        "/api/v1/scenarios", headers=admin_headers,
        json={
            "code": f"unsafe-{suffix}", "title": "Unsafe payload",
            "description": "This endpoint must not accept executable commands.",
            "expected_signal": "No command field", "enabled": True, "command": "whoami",
        },
    ).status_code == 422

    with m07_environment.factory.begin() as session:
        hypervisor = Hypervisor(name=f"simulation-fixture-{suffix}", kind="virtualbox", enabled=True)
        session.add(hypervisor)
        session.flush()
        source = VirtualMachine(
            hypervisor_id=hypervisor.id, identifier=f"source-{suffix}", name="Isolated source",
            observed_status="stopped", stale=False,
        )
        target = VirtualMachine(
            hypervisor_id=hypervisor.id, identifier=f"target-{suffix}", name="Isolated target",
            observed_status="stopped", stale=False,
        )
        session.add_all([source, target])
        session.flush()
        target_asset = Asset(
            name=f"Simulation target asset {suffix}",
            hostname=f"target-{suffix}.test",
            hostname_normalized=f"target-{suffix}.test",
            asset_type="server",
            registration_source="virtual_machine",
        )
        session.add(target_asset)
        session.flush()
        session.add(VirtualMachineAsset(vm_id=target.id, asset_id=target_asset.id))
        agent = SecurityAgent(
            manager_key=f"simulation-fixture-{suffix}",
            external_id="001",
            name=f"target-agent-{suffix}",
            status="active",
            asset_id=target_asset.id,
        )
        session.add(agent)
        session.flush()
        source_id, target_id = source.id, target.id
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer_role is not None
        viewer = User(
            username=f"simulation-viewer-{suffix}", password_hash=hash_password("simulation-viewer-password"),
            display_name="Simulation Viewer", role_id=viewer_role.id, active=True,
        )
        session.add(viewer)
        session.flush()
        viewer_username = viewer.username

    created = m07_environment.client.post(
        "/api/v1/simulations", headers=admin_headers,
        json={"scenario_id": scenario_id, "source_vm_id": source_id, "target_vm_id": target_id},
    )
    assert created.status_code == 201, created.text
    simulation_id = created.json()["id"]
    assert created.json()["status"] == "planned" and created.json()["result"] is None
    assert m07_environment.client.post(
        "/api/v1/simulations", headers=admin_headers,
        json={"scenario_id": scenario_id, "source_vm_id": source_id, "target_vm_id": source_id},
    ).status_code == 422
    started = m07_environment.client.post(f"/api/v1/simulations/{simulation_id}/start", headers=admin_headers)
    assert started.status_code == 200 and started.json()["status"] == "running"
    assert m07_environment.client.post(f"/api/v1/simulations/{simulation_id}/start", headers=admin_headers).status_code == 409
    suggestions_url = f"/api/v1/simulations/{simulation_id}/alert-suggestions"
    assert m07_environment.client.get(suggestions_url, headers=admin_headers).json() == []
    with m07_environment.factory.begin() as session:
        started_session = session.get(SimulationSession, simulation_id)
        assert started_session is not None and started_session.started_at is not None
        event_at = datetime.now(UTC) - timedelta(seconds=3)
        started_session.started_at = event_at - timedelta(seconds=10)
        earlier_event_at = event_at - timedelta(seconds=4)
        target_agent = session.scalar(select(SecurityAgent).where(SecurityAgent.name == f"target-agent-{suffix}"))
        assert target_agent is not None
        alert = SecurityAlert(
            manager_key=f"simulation-fixture-{suffix}", external_id=f"alert-{suffix}",
            rule_id="isolated-fixture-rule", rule_level=5, severity="medium",
            description="Isolated fixture evidence", raw_json={"fixture": True}, raw_sha256="c" * 64,
            source_generation="fixture", source_offset_start=0, source_offset_end=1,
            agent_id=target_agent.id, agent_external_id=target_agent.external_id, agent_name=target_agent.name,
            event_at=event_at,
            ingested_at=event_at + timedelta(seconds=1),
        )
        earlier_alert = SecurityAlert(
            manager_key=f"simulation-fixture-{suffix}", external_id=f"earlier-alert-{suffix}",
            rule_id="isolated-earlier-fixture-rule", rule_level=5, severity="medium",
            description="Earlier isolated fixture evidence", raw_json={"fixture": True}, raw_sha256="d" * 64,
            source_generation="fixture", source_offset_start=2, source_offset_end=3,
            agent_id=target_agent.id, agent_external_id=target_agent.external_id, agent_name=target_agent.name,
            event_at=earlier_event_at,
            ingested_at=earlier_event_at + timedelta(seconds=1),
        )
        session.add_all([alert, earlier_alert])
        session.flush()
        alert_id = alert.id
        earlier_alert_id = earlier_alert.id
        admin_id = session.scalar(select(User.id).where(User.username == m07_environment.admin_username))
        assert admin_id is not None
        session.add_all([
            Notification(
                user_id=admin_id,
                alert_id=alert_id,
                incident_id=None,
                kind="incident.created",
                event_key=f"simulation-alert-later-{suffix}",
                payload_json={"alert_id": alert_id},
                created_at=event_at + timedelta(seconds=2),
            ),
            Notification(
                user_id=admin_id,
                alert_id=earlier_alert_id,
                incident_id=None,
                kind="incident.created",
                event_key=f"simulation-alert-earlier-{suffix}",
                payload_json={"alert_id": earlier_alert_id},
                created_at=earlier_event_at + timedelta(seconds=1),
            ),
        ])
    suggestions = m07_environment.client.get(suggestions_url, headers=admin_headers)
    assert suggestions.status_code == 200
    assert len(suggestions.json()) == 2
    assert suggestions.json()[0]["alert_id"] == alert_id
    assert "target_agent_asset" in suggestions.json()[0]["match_signals"]
    assert m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/finish", headers=admin_headers,
        json={"result": {"evidence_source": "unknown", "detected": True}},
    ).status_code == 422
    assert m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/finish", headers=admin_headers,
        json={"result": {
            "evidence_source": "correlated_alert", "detected": True,
        }},
    ).status_code == 409
    assert m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/finish", headers=admin_headers,
        json={"result": {
            "evidence_source": "correlated_alert", "detected": True, "detection_latency_ms": 0,
        }},
    ).status_code == 422
    confirmed = m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/alerts/confirm",
        headers=admin_headers,
        json={"alert_id": alert_id},
    )
    assert confirmed.status_code == 201, confirmed.text
    assert confirmed.json()["match_method"] == "confirmed_source"
    assert datetime.fromisoformat(confirmed.json()["notification_at"].replace("Z", "+00:00")) == event_at + timedelta(seconds=2)
    confirmed_earlier = m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/alerts/confirm",
        headers=admin_headers,
        json={"alert_id": earlier_alert_id},
    )
    assert confirmed_earlier.status_code == 201, confirmed_earlier.text
    assert datetime.fromisoformat(confirmed_earlier.json()["notification_at"].replace("Z", "+00:00")) == earlier_event_at + timedelta(seconds=1)
    finished = m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/finish", headers=admin_headers,
        json={"result": {"evidence_source": "correlated_alert", "detected": True}},
    )
    assert finished.status_code == 200 and finished.json()["status"] == "completed"
    assert finished.json()["result"]["detection_latency_ms"] == 6_000
    assert finished.json()["result"]["notification_latency_ms"] == 1_000
    timeline_alerts = {item["alert_id"]: item for item in finished.json()["alerts"]}
    assert datetime.fromisoformat(timeline_alerts[earlier_alert_id]["notification_at"].replace("Z", "+00:00")) == earlier_event_at + timedelta(seconds=1)
    assert m07_environment.client.post(f"/api/v1/simulations/{simulation_id}/finish", headers=admin_headers, json={}).status_code == 409
    assert m07_environment.client.post(
        f"/api/v1/simulations/{simulation_id}/alerts", headers=admin_headers,
        json={"alert_id": alert_id, "match_method": "manual", "match_reason": "Reviewed isolated fixture identity."},
    ).status_code == 409

    manual_session = m07_environment.client.post(
        "/api/v1/simulations", headers=admin_headers,
        json={"scenario_id": scenario_id, "source_vm_id": source_id, "target_vm_id": target_id},
    )
    assert manual_session.status_code == 201
    manual_session_id = manual_session.json()["id"]
    assert m07_environment.client.post(
        f"/api/v1/simulations/{manual_session_id}/start", headers=admin_headers
    ).status_code == 200
    manual_link = m07_environment.client.post(
        f"/api/v1/simulations/{manual_session_id}/alerts", headers=admin_headers,
        json={"alert_id": alert_id, "match_method": "manual", "match_reason": "Isolated manual review only."},
    )
    assert manual_link.status_code == 201 and manual_link.json()["match_method"] == "manual"
    assert m07_environment.client.post(
        f"/api/v1/simulations/{manual_session_id}/finish", headers=admin_headers,
        json={"result": {"evidence_source": "correlated_alert", "detected": True}},
    ).status_code == 409
    assert m07_environment.client.post(
        f"/api/v1/simulations/{manual_session_id}/cancel", headers=admin_headers
    ).status_code == 200

    observed_session = m07_environment.client.post(
        "/api/v1/simulations", headers=admin_headers,
        json={"scenario_id": scenario_id, "source_vm_id": source_id, "target_vm_id": target_id},
    )
    assert observed_session.status_code == 201
    observed_session_id = observed_session.json()["id"]
    assert m07_environment.client.post(
        f"/api/v1/simulations/{observed_session_id}/start", headers=admin_headers
    ).status_code == 200
    missing_manual_notes = m07_environment.client.post(
        f"/api/v1/simulations/{observed_session_id}/finish", headers=admin_headers,
        json={"result": {"evidence_source": "manual", "detected": True}},
    )
    assert missing_manual_notes.status_code == 422
    no_timestamped_evidence = m07_environment.client.post(
        f"/api/v1/simulations/{observed_session_id}/finish", headers=admin_headers,
        json={
            "result": {
                "evidence_source": "manual",
                "detected": True,
                "notes": "Operator observed the alert in the monitored target console.",
            }
        },
    )
    assert no_timestamped_evidence.status_code == 409
    assert no_timestamped_evidence.json()["code"] == "timestamped_manual_evidence_required"
    with m07_environment.factory.begin() as session:
        observed = session.get(SimulationSession, observed_session_id)
        assert observed is not None
        observed.started_at = event_at - timedelta(seconds=1)
    manual_evidence_link = m07_environment.client.post(
        f"/api/v1/simulations/{observed_session_id}/alerts", headers=admin_headers,
        json={
            "alert_id": alert_id,
            "match_method": "manual",
            "match_reason": "Operator reviewed the event timestamp and session window.",
        },
    )
    assert manual_evidence_link.status_code == 201
    manually_finished = m07_environment.client.post(
        f"/api/v1/simulations/{observed_session_id}/finish", headers=admin_headers,
        json={
            "result": {
                "evidence_source": "manual",
                "detected": True,
                "notes": "Operator observed the alert in the monitored target console.",
            }
        },
    )
    assert manually_finished.status_code == 200
    assert manually_finished.json()["status"] == "completed"
    assert manually_finished.json()["result"] == {
        "detected": True,
        "detection_latency_ms": None,
        "notification_latency_ms": None,
        "evidence_source": "manual",
        "notes": "Operator observed the alert in the monitored target console.",
    }

    planned = m07_environment.client.post(
        "/api/v1/simulations", headers=admin_headers,
        json={"scenario_id": scenario_id, "source_vm_id": source_id, "target_vm_id": target_id},
    )
    assert planned.status_code == 201
    planned_id = planned.json()["id"]
    cancelled = m07_environment.client.post(f"/api/v1/simulations/{planned_id}/cancel", headers=admin_headers)
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
    assert m07_environment.client.post(f"/api/v1/simulations/{planned_id}/cancel", headers=admin_headers).status_code == 200

    with m07_environment.factory.begin() as session:
        scenario = session.get(AttackScenario, scenario_id)
        assert scenario is not None
        scenario.enabled = False
        session.add(SimulationSession(
            scenario_id=scenario_id, user_id=session.scalar(select(User.id).where(User.username == m07_environment.admin_username)),
            source_vm_id=source_id, target_vm_id=target_id, status="planned",
        ))
        session.flush()
        disabled_session = session.scalar(
            select(SimulationSession.id).where(
                SimulationSession.scenario_id == scenario_id, SimulationSession.status == "planned",
                SimulationSession.id.not_in([planned_id]),
            ).order_by(SimulationSession.id.desc()).limit(1)
        )
    assert disabled_session is not None
    assert m07_environment.client.post(f"/api/v1/simulations/{disabled_session}/start", headers=admin_headers).status_code == 409

    viewer_headers = _login(m07_environment, viewer_username, "simulation-viewer-password")
    assert m07_environment.client.get(f"/api/v1/simulations/{simulation_id}", headers=viewer_headers).status_code == 404
    assert m07_environment.client.get(suggestions_url, headers=viewer_headers).status_code == 403
    viewer_page = m07_environment.client.get("/api/v1/simulations", headers=viewer_headers)
    assert viewer_page.status_code == 200 and viewer_page.json()["total"] == 0
    with m07_environment.factory() as session:
        verified_source = session.get(VirtualMachine, source_id)
        verified_target = session.get(VirtualMachine, target_id)
        assert verified_source is not None and verified_target is not None
        assert verified_source.observed_status == verified_target.observed_status == "stopped"
        assert session.scalar(select(func.count()).select_from(VMJob).where(VMJob.vm_id.in_([source_id, target_id]))) == 0
        assert session.scalar(select(func.count()).select_from(SimulationAlert).where(SimulationAlert.session_id == simulation_id)) == 2
        assert session.scalar(
            select(func.count()).select_from(AuditLog).where(
                AuditLog.action == "simulation.alert.confirm",
                AuditLog.entity_type == "simulation",
                AuditLog.entity_id == str(simulation_id),
                AuditLog.result == "success",
            )
        ) == 2


def test_simulation_latency_requires_valid_monotonic_utc_timestamps() -> None:
    start = datetime(2026, 12, 27, 16, 0, tzinfo=UTC)
    assert _elapsed_milliseconds(start + timedelta(seconds=1, milliseconds=234, microseconds=567), start) == 1234
    assert _elapsed_milliseconds(None, start) is None
    assert _elapsed_milliseconds(start, None) is None
    assert _elapsed_milliseconds(datetime(2026, 12, 27, 16, 0), start) is None
    assert _elapsed_milliseconds(start, start + timedelta(microseconds=1)) is None


def test_simulation_partial_unique_index_serializes_concurrent_target_start(m07_environment: M07Environment) -> None:
    suffix = uuid4().hex[:8]
    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        scenario = session.scalar(select(AttackScenario).where(AttackScenario.enabled.is_(True)))
        assert admin is not None and scenario is not None
        hypervisor = Hypervisor(name=f"simulation-concurrency-{suffix}", kind="vmware", enabled=True)
        session.add(hypervisor)
        session.flush()
        source = VirtualMachine(hypervisor_id=hypervisor.id, identifier=f"source-{suffix}", name="Concurrency source")
        target = VirtualMachine(hypervisor_id=hypervisor.id, identifier=f"target-{suffix}", name="Concurrency target")
        session.add_all([source, target])
        session.flush()
        simulations = [
            SimulationSession(scenario_id=scenario.id, user_id=admin.id, source_vm_id=source.id, target_vm_id=target.id, status="planned")
            for _ in range(2)
        ]
        session.add_all(simulations)
        session.flush()
        simulation_ids = [row.id for row in simulations]

    barrier = Barrier(2)

    def start_concurrently(simulation_id: int) -> str:
        with m07_environment.factory() as session:
            actor = session.scalar(select(User).where(User.username == m07_environment.admin_username))
            assert actor is not None

            try:
                from app.services.simulations import start_session
                barrier.wait(timeout=10)
                start_session(session, actor, simulation_id, "isolated-concurrency")
                return "started"
            except Exception as exc:
                if getattr(exc, "code", None) == "target_busy":
                    return "target_busy"
                raise

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(start_concurrently, simulation_ids))
    assert sorted(outcomes) == ["started", "target_busy"]
    with m07_environment.factory() as session:
        assert session.scalar(
            select(func.count()).select_from(SimulationSession).where(
                SimulationSession.id.in_(simulation_ids), SimulationSession.status == "running"
            )
        ) == 1


def test_report_exports_are_filtered_bounded_role_scoped_and_formula_safe(
    m07_environment: M07Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    m07_environment.client.cookies.clear()
    admin_headers = _login(m07_environment, m07_environment.admin_username)
    suffix = uuid4().hex[:8]
    with m07_environment.factory.begin() as session:
        admin = session.scalar(select(User).where(User.username == m07_environment.admin_username))
        operator_role = session.scalar(select(Role).where(Role.name == "operator"))
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert admin is not None and operator_role is not None and viewer_role is not None
        assets = [
            Asset(
                name=f"=SUM(1,1), \"Máy chủ\"\nNode-{suffix}", hostname=f"formula-{suffix}.example.invalid",
                hostname_normalized=f"formula-{suffix}.example.invalid", asset_type="server", criticality="low",
            ),
            Asset(
                name=f" \t@HYPERLINK(\"https://invalid.example\")-{suffix}", hostname=f"unicode-{suffix}.example.invalid",
                hostname_normalized=f"unicode-{suffix}.example.invalid", asset_type="server", criticality="medium",
            ),
        ]
        alert = SecurityAlert(
            manager_key=f"report-fixture-{suffix}", external_id=f"alert-{suffix}", agent_name="fixture-agent",
            rule_id="fixture-rule", rule_level=7, severity="high", description="=HYPERLINK(\"x\")",
            raw_json={"private": "must-not-export", "rule": {"groups": ["syscheck", "syscheck_entry_added"]}}, raw_sha256="d" * 64, source_generation="fixture",
            source_offset_start=0, source_offset_end=1,
        )
        incident = Incident(title=f"Fixture incident {suffix}", priority="high", status="open", creator_id=admin.id)
        session.add_all([*assets, alert, incident])
        session.flush()
        operator = User(
            username=f"report-operator-{suffix}", password_hash=hash_password("report-operator-password"),
            display_name="Report Operator", role_id=operator_role.id, active=True,
        )
        viewer = User(
            username=f"report-viewer-{suffix}", password_hash=hash_password("report-viewer-password"),
            display_name="Report Viewer", role_id=viewer_role.id, active=True,
        )
        session.add_all([operator, viewer])
        session.flush()
        operator_username, viewer_username = operator.username, viewer.username
        alert_id = alert.id

    assets_response = m07_environment.client.get(f"/api/v1/reports/assets.csv?asset_type=server&search={suffix}", headers=admin_headers)
    assert assets_response.status_code == 200, assets_response.text
    assert "attachment; filename=\"cyberlab-assets-" in assets_response.headers["content-disposition"]
    asset_rows = list(csv.reader(io.StringIO(assets_response.content.decode("utf-8-sig"))))
    assert asset_rows[0] == ["id", "name", "hostname", "ip_address", "asset_type", "criticality", "registration_source", "created_at"]
    matching_rows = [row for row in asset_rows[1:] if suffix in row[1]]
    assert len(matching_rows) == 2
    assert matching_rows[0][1].startswith("'=SUM") and ', "Máy chủ"\nNode-' in matching_rows[0][1]
    assert matching_rows[1][1].startswith("' \t@HYPERLINK")
    assert "password_hash" not in asset_rows[0] and "raw_json" not in asset_rows[0]
    from app.api.v1 import reports
    with monkeypatch.context() as bounded_export:
        bounded_export.setattr(reports, "MAX_EXPORT_ROWS", 1)
        too_large = m07_environment.client.get(f"/api/v1/reports/assets.csv?search={suffix}", headers=admin_headers)
    assert too_large.status_code == 413

    alert_response = m07_environment.client.get("/api/v1/reports/alerts.csv?severity=high&triage_status=open", headers=admin_headers)
    assert alert_response.status_code == 200, alert_response.text
    alert_rows = list(csv.reader(io.StringIO(alert_response.content.decode("utf-8-sig"))))
    fixture_alert_row = next(row for row in alert_rows[1:] if row[0] == str(alert_id))
    assert alert_rows[0][3] == "event_category"
    assert fixture_alert_row[3] == "security_event"
    assert fixture_alert_row[6].startswith("'=HYPERLINK")
    status_export = m07_environment.client.get(
        "/api/v1/reports/alerts.csv?event_category=system_status", headers=admin_headers
    )
    assert status_export.status_code == 200, status_export.text
    status_rows = list(csv.reader(io.StringIO(status_export.content.decode("utf-8-sig"))))
    assert all(row[3] == "system_status" for row in status_rows[1:])
    assert "raw_json" not in alert_rows[0] and "raw_sha256" not in alert_rows[0]
    assert m07_environment.client.get("/api/v1/reports/alerts.csv?search=unexpected", headers=admin_headers).status_code == 422

    incidents_response = m07_environment.client.get("/api/v1/reports/incidents.csv?status=open", headers=admin_headers)
    assert incidents_response.status_code == 200
    incident_rows = list(csv.reader(io.StringIO(incidents_response.content.decode("utf-8-sig"))))
    assert any(suffix in row[1] for row in incident_rows[1:])

    operator_headers = _login(m07_environment, operator_username, "report-operator-password")
    assert m07_environment.client.get("/api/v1/reports/assets.csv", headers=operator_headers).status_code == 200
    assert m07_environment.client.get("/api/v1/reports/alerts.csv", headers=operator_headers).status_code == 403
    viewer_headers = _login(m07_environment, viewer_username, "report-viewer-password")
    assert m07_environment.client.get("/api/v1/reports/assets.csv", headers=viewer_headers).status_code == 403
    with m07_environment.factory() as session:
        export_audits = list(session.scalars(select(AuditLog).where(
            AuditLog.action == "report.export", AuditLog.entity_type == "report",
        )))
        assert len(export_audits) >= 4
        for row in export_audits:
            assert isinstance(row.details_json, dict)
            assert set(row.details_json) <= {"filter_names", "row_count"}
