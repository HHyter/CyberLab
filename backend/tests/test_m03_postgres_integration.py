"""End-to-end auth/authorization checks against a dedicated PostgreSQL test DB."""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.api.v1.auth import login_limiter
from app.api.v1.hypervisors import get_hypervisor_service
from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url, get_session
from app.integrations.hypervisor_contracts import (
    ActionResult,
    Capability,
    HypervisorError,
    Observation,
    ProviderInfo,
    ProviderKind,
    ProviderSnapshot,
    VMIdentity,
    VMState,
)
from app.main import create_app
from app.models import AuditLog
from app.services.auth import create_first_admin
from app.services.hypervisors import HypervisorDiscovery

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL:
    pytest.fail("TEST_DATABASE_URL is required; PostgreSQL integration tests must not be skipped.")

TEST_URL = make_url(TEST_DATABASE_URL)
if TEST_URL.database != "cyberlab_test":
    pytest.fail("TEST_DATABASE_URL must point exactly to the dedicated cyberlab_test database.")
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_MIGRATION_DATABASE_URL:
    pytest.fail("TEST_MIGRATION_DATABASE_URL is required; migration/runtime separation must not be skipped.")
TEST_MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_MIGRATION_URL.database != "cyberlab_test" or TEST_MIGRATION_URL.username == TEST_URL.username:
    pytest.fail("TEST_MIGRATION_DATABASE_URL must use a distinct role in cyberlab_test.")


@pytest.fixture(scope="module")
def postgres_client():
    backend = Path(__file__).resolve().parents[1]
    # Keep the raw environment URL for connection; str(URL) masks its password.
    previous = os.environ.get("MIGRATION_DATABASE_URL")
    previous_schema = os.environ.get("MIGRATION_SCHEMA")
    previous_runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE")
    schema = f"m03_test_{uuid4().hex}"
    os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
    os.environ["CYBERLAB_RUNTIME_ROLE"] = TEST_URL.username or ""
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m03-tests-migration")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m03-tests-runtime")
    try:
        with runtime_engine.connect() as connection:
            current_db, is_superuser = connection.execute(
                text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
            ).one()
            if current_db != TEST_URL.database or is_superuser:
                pytest.fail("PostgreSQL tests require the named non-superuser test database role.")

        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        migration_engine.dispose()

        @event.listens_for(runtime_engine, "connect")
        def set_isolated_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{schema}"')
            finally:
                cursor.close()

        # The preflight connection was opened before the search-path listener.
        # Discard it so every application session uses only this disposable schema.
        runtime_engine.dispose()

        os.environ["MIGRATION_SCHEMA"] = schema
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "head")

        factory = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
        with factory.begin() as session:
            admin = create_first_admin(session, "m03admin", "M03 Administrator", "temporary-test-password")
            admin_id = admin.id

        def override_session():
            with factory() as session:
                yield session

        application = create_app()
        application.dependency_overrides[get_session] = override_session
        with TestClient(application) as client:
            yield client
        with factory() as session:
            assert session.query(AuditLog).filter_by(actor_id=admin_id).count() > 0
    finally:
        try:
            with migration_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            migration_engine.dispose()
            runtime_engine.dispose()
        if previous is None:
            os.environ.pop("MIGRATION_DATABASE_URL", None)
        else:
            os.environ["MIGRATION_DATABASE_URL"] = previous
        if previous_schema is None:
            os.environ.pop("MIGRATION_SCHEMA", None)
        else:
            os.environ["MIGRATION_SCHEMA"] = previous_schema
        if previous_runtime_role is None:
            os.environ.pop("CYBERLAB_RUNTIME_ROLE", None)
        else:
            os.environ["CYBERLAB_RUNTIME_ROLE"] = previous_runtime_role


def test_auth_user_crud_roles_rbac_csrf_and_audit(postgres_client):
    client = postgres_client
    origin = "http://127.0.0.1:5173"
    origin_header = {"Origin": origin}

    response = client.get("/api/v1/users")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"

    foreign_origin = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://untrusted.example"},
        json={"username": "m03admin", "password": "temporary-test-password"},
    )
    assert foreign_origin.status_code == 403

    response = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "m03admin", "password": "temporary-test-password"},
    )
    assert response.status_code == 200
    admin_csrf = response.json()["csrf_token"]
    cookie_header = response.headers["set-cookie"].casefold()
    assert "httponly" in cookie_header
    assert "samesite=strict" in cookie_header
    assert "path=/" in cookie_header
    assert "secure" not in cookie_header
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.get("/api/v1/users").status_code == 200

    invalid_known = client.post(
        "/api/v1/auth/login", headers=origin_header,
        json={"username": "m03admin", "password": "incorrect-test-password"},
    )
    invalid_unknown = client.post(
        "/api/v1/auth/login", headers=origin_header,
        json={"username": "unknownuser", "password": "incorrect-test-password"},
    )
    assert invalid_known.status_code == invalid_unknown.status_code == 401
    assert invalid_known.json()["message"] == invalid_unknown.json()["message"]
    injection_name = client.post(
        "/api/v1/auth/login", headers=origin_header,
        json={"username": "admin' OR 1=1 --", "password": "irrelevant"},
    )
    assert injection_name.status_code == 422

    self_disable = client.delete(
        "/api/v1/users/1", headers={**origin_header, "X-CSRF-Token": admin_csrf}
    )
    assert self_disable.status_code == 409

    invalid_user = client.post(
        "/api/v1/users",
        headers={**origin_header, "X-CSRF-Token": admin_csrf},
        json={"username": "bad_user", "display_name": "Bad", "password": "short", "role_id": 99999},
    )
    assert invalid_user.status_code == 422

    response = client.post(
        "/api/v1/users",
        headers=origin_header,
        json={"username": "operator1", "display_name": "Operator", "password": "long-test-password", "role_id": 2},
    )
    assert response.status_code == 403

    headers = {**origin_header, "X-CSRF-Token": admin_csrf}
    response = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "operator1", "display_name": "Operator", "password": "long-test-password", "role_id": 2},
    )
    assert response.status_code == 201
    user_id = response.json()["id"]

    duplicate_user = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "operator1", "display_name": "Duplicate", "password": "long-test-password", "role_id": 2},
    )
    assert duplicate_user.status_code == 409

    response = client.patch(
        f"/api/v1/users/{user_id}", headers=headers, json={"display_name": "Operator Updated"}
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "Operator Updated"

    roles = client.get("/api/v1/roles").json()["items"]
    viewer = next(role for role in roles if role["name"] == "viewer")
    response = client.patch(
        f"/api/v1/roles/{viewer['id']}",
        headers=headers,
        json={"permission_codes": ["inventory:read"]},
    )
    assert response.status_code == 200
    assert response.json()["permissions"] == ["inventory:read"]
    admin_role = next(role for role in roles if role["name"] == "admin")
    response = client.patch(
        f"/api/v1/roles/{admin_role['id']}", headers=headers, json={"permission_codes": []}
    )
    assert response.status_code == 422

    response = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "username": "viewer1",
            "display_name": "Viewer",
            "password": "long-viewer-password",
            "role_id": viewer["id"],
        },
    )
    assert response.status_code == 201

    with TestClient(client.app) as operator_client:
        operator_login = operator_client.post(
            "/api/v1/auth/login",
            headers=origin_header,
            json={"username": "operator1", "password": "long-test-password"},
        )
        assert operator_login.status_code == 200
        assert operator_client.get("/api/v1/auth/me").status_code == 200
        response = client.delete(f"/api/v1/users/{user_id}", headers=headers)
        assert response.status_code == 204
        assert operator_client.get("/api/v1/auth/me").status_code == 401
    disabled_login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "operator1", "password": "long-test-password"},
    )
    assert disabled_login.status_code == 401

    password_change = client.post(
        "/api/v1/auth/password",
        headers=headers,
        json={"current_password": "temporary-test-password", "new_password": "temporary-new-password"},
    )
    assert password_change.status_code == 204
    cleared_cookie = password_change.headers["set-cookie"].casefold()
    assert "max-age=0" in cleared_cookie
    assert "httponly" in cleared_cookie
    assert "samesite=strict" in cleared_cookie
    assert client.get("/api/v1/auth/me").status_code == 401
    old_password_login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "m03admin", "password": "temporary-test-password"},
    )
    assert old_password_login.status_code == 401
    new_password_login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "m03admin", "password": "temporary-new-password"},
    )
    assert new_password_login.status_code == 200
    admin_csrf = new_password_login.json()["csrf_token"]
    headers = {**origin_header, "X-CSRF-Token": admin_csrf}
    assert client.get("/api/v1/auth/me").status_code == 200

    logged = client.get("/api/v1/audit-logs?page=1&page_size=100").json()["items"]
    actions = {entry["action"] for entry in logged}
    assert {"auth.login", "auth.password.change", "users.create", "users.update", "users.disable", "roles.permissions.update"} <= actions
    admin_id = client.get("/api/v1/auth/me").json()["user"]["id"]
    sample = next(
        entry for entry in logged
        if entry["actor_id"] == admin_id and entry["action"] == "auth.login" and entry["result"] == "success"
    )
    sample_time = datetime.fromisoformat(sample["created_at"])
    filtered = client.get(
        "/api/v1/audit-logs",
        params={
            "actor_id": admin_id,
            "action": "auth.login",
            "entity_type": sample["entity_type"],
            "result": "success",
            "from": sample_time.isoformat(),
            "to": sample_time.isoformat(),
            "page_size": 100,
        },
    )
    assert filtered.status_code == 200
    assert any(item["id"] == sample["id"] for item in filtered.json()["items"])
    assert all(item["actor_id"] == admin_id for item in filtered.json()["items"])
    entity_sample = next(entry for entry in logged if entry["action"] == "users.create" and entry["entity_id"])
    entity_filtered = client.get(
        "/api/v1/audit-logs",
        params={"entity_type": entity_sample["entity_type"], "entity_id": entity_sample["entity_id"], "page_size": 100},
    )
    assert entity_filtered.status_code == 200
    assert any(item["id"] == entity_sample["id"] for item in entity_filtered.json()["items"])
    assert all(item["entity_id"] == entity_sample["entity_id"] for item in entity_filtered.json()["items"])
    assert client.get("/api/v1/audit-logs", params={"entity_id": "x" * 129}).status_code == 422
    assert client.get("/api/v1/audit-logs?actor_id=0").status_code == 422
    naive_time = sample_time.replace(tzinfo=None).isoformat()
    assert client.get("/api/v1/audit-logs", params={"from": naive_time}).json()["code"] == "invalid_time_filter"
    assert client.get(
        "/api/v1/audit-logs",
        params={"from": (sample_time + timedelta(seconds=1)).isoformat(), "to": sample_time.isoformat()},
    ).json()["code"] == "invalid_time_range"

    response = client.post("/api/v1/auth/logout", headers=origin_header)
    assert response.status_code == 403
    response = client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 204
    logout_cookie = response.headers["set-cookie"].casefold()
    assert "max-age=0" in logout_cookie
    assert "httponly" in logout_cookie
    assert "samesite=strict" in logout_cookie
    assert client.get("/api/v1/auth/me").status_code == 401

    viewer_login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "viewer1", "password": "long-viewer-password"},
    )
    assert viewer_login.status_code == 200
    assert client.get("/api/v1/dashboard").status_code == 200
    assert client.get("/api/v1/users").status_code == 403
    assert client.get("/api/v1/audit-logs").status_code == 403

    # Exercise both the per-IP throttle and Retry-After after other login
    # workflows are complete; a successful login clears the active bucket.
    for index in range(5):
        limited = client.post(
            "/api/v1/auth/login",
            headers=origin_header,
            json={"username": f"missing{index}", "password": "wrong-test-password"},
        )
        assert limited.status_code == 401
    throttled = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "missing5", "password": "wrong-test-password"},
    )
    assert throttled.status_code == 429
    assert int(throttled.headers["Retry-After"]) > 0


def test_m04_provider_api_rbac_audit_and_safe_errors(postgres_client):
    client = postgres_client
    origin = "http://127.0.0.1:5173"
    origin_header = {"Origin": origin}
    for key in (
        "testclient:ip",
        "testclient:account:m03admin",
        "testclient:account:m04viewer",
    ):
        login_limiter.clear(key)
    client.cookies.clear()
    assert client.get("/api/v1/hypervisors").status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "m03admin", "password": "temporary-new-password"},
    )
    assert login.status_code == 200
    headers = {**origin_header, "X-CSRF-Token": login.json()["csrf_token"]}
    roles = client.get("/api/v1/roles").json()["items"]
    viewer_role = next(role for role in roles if role["name"] == "viewer")
    created = client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "m04viewer", "display_name": "M04 Viewer", "password": "m04-viewer-test-password", "role_id": viewer_role["id"]},
    )
    assert created.status_code == 201

    identity = VMIdentity(ProviderKind.VIRTUALBOX, "01234567-89ab-cdef-0123-456789abcdef")
    now = datetime.now(UTC)
    observation = Observation(identity, "Lab VM", VMState.STOPPED, "poweroff", now, identity.external_id)

    class StubService:
        fail = False
        calls = []

        async def discover(self):
            info = ProviderInfo(ProviderKind.VIRTUALBOX, True, "7.2.0", frozenset(Capability))
            snapshot = ProviderSnapshot(ProviderKind.VIRTUALBOX, True, (observation,), now, True)
            return HypervisorDiscovery((info,), (snapshot,), (observation,), now, True)

        async def perform(self, target, action):
            self.calls.append((target, action))
            if self.fail:
                raise HypervisorError("provider_action_failed", r"C:\secret\machine.vmx password=do-not-leak")
            return ActionResult(target, action, True, True, VMState.RUNNING, now)

    service = StubService()
    client.app.dependency_overrides[get_hypervisor_service] = lambda: service
    try:
        discovery = client.get("/api/v1/hypervisors")
        assert discovery.status_code == 200
        assert discovery.json()["items"][0]["state"] == "stopped"
        assert "target_ref" not in discovery.text

        with TestClient(client.app) as viewer_client:
            viewer_login = viewer_client.post(
                "/api/v1/auth/login",
                headers=origin_header,
                json={"username": "m04viewer", "password": "m04-viewer-test-password"},
            )
            assert viewer_login.status_code == 200
            denied = viewer_client.post(
                f"/api/v1/hypervisors/{identity.provider.value}/{identity.external_id}/actions",
                headers={**origin_header, "X-CSRF-Token": viewer_login.json()["csrf_token"]},
                json={"action": "start"},
            )
            assert denied.status_code == 403
            assert service.calls == []

        accepted = client.post(
            f"/api/v1/hypervisors/{identity.provider.value}/{identity.external_id}/actions",
            headers=headers,
            json={"action": "start"},
        )
        assert accepted.status_code == 200
        assert accepted.json()["accepted"] is True
        assert accepted.json()["completed"] is True
        assert len(service.calls) == 1

        service.fail = True
        failed = client.post(
            f"/api/v1/hypervisors/{identity.provider.value}/{identity.external_id}/actions",
            headers=headers,
            json={"action": "start"},
        )
        assert failed.status_code == 502
        assert "secret" not in failed.text.casefold()
        assert "password" not in failed.text.casefold()

        logs = client.get("/api/v1/audit-logs?page=1&page_size=100").json()["items"]
        vm_logs = [entry for entry in logs if entry["entity_type"] == "virtual_machine"]
        assert {entry["result"] for entry in vm_logs} >= {"accepted", "failed"}
        assert all(entry["request_id"] for entry in vm_logs)
        assert all("secret" not in str(entry["details_json"]).casefold() for entry in vm_logs)
    finally:
        client.app.dependency_overrides.pop(get_hypervisor_service, None)
