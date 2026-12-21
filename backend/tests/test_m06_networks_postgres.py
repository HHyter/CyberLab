"""Network inventory CRUD and permissions on disposable schemas in cyberlab_test."""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.api.v1.dependencies import get_session
from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url
from app.main import create_app
from app.models.inventory import Hypervisor, VirtualMachine
from app.services.auth import create_first_admin

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
    pytest.fail("TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are required; network tests must not be skipped.")
TEST_URL = make_url(TEST_DATABASE_URL)
MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_URL.database != "cyberlab_test" or MIGRATION_URL.database != "cyberlab_test":
    pytest.fail("Network tests may only connect to the dedicated cyberlab_test database.")
if TEST_URL.username == MIGRATION_URL.username:
    pytest.fail("Network tests require separate runtime and migration roles.")


@dataclass
class NetworkEnvironment:
    client: TestClient
    factory: sessionmaker[Session]
    runtime_engine: Engine
    migration_engine: Engine
    schema: str
    admin_username: str
    vm_id: int


@pytest.fixture(scope="module")
def network_environment() -> Iterator[NetworkEnvironment]:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m06_test_{uuid4().hex}"
    admin_username = f"network-admin-{uuid4().hex[:8]}"
    previous = {name: os.environ.get(name) for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")}
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m06-net-migration")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m06-net-runtime")
    os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
    os.environ["MIGRATION_SCHEMA"] = schema
    os.environ["CYBERLAB_RUNTIME_ROLE"] = TEST_URL.username or ""
    try:
        with runtime_engine.connect() as connection:
            database, superuser, address = connection.execute(
                text(
                    "SELECT current_database(), role.rolsuper, inet_server_addr()::text "
                    "FROM pg_roles role WHERE role.rolname=current_user"
                )
            ).one()
            if database != "cyberlab_test" or superuser or (address or "").split("/")[0] not in {"127.0.0.1", "::1"}:
                pytest.fail("Network tests require loopback PostgreSQL cyberlab_test and a non-superuser runtime role.")
            if connection.scalar(text("SELECT count(*) FROM pg_auth_members WHERE member=current_user::regrole::oid")):
                pytest.fail("Network test runtime role must not inherit or assume PostgreSQL roles.")
        with migration_engine.connect() as connection:
            database, superuser, address = connection.execute(
                text(
                    "SELECT current_database(), role.rolsuper, inet_server_addr()::text "
                    "FROM pg_roles role WHERE role.rolname=current_user"
                )
            ).one()
            if database != "cyberlab_test" or superuser or (address or "").split("/")[0] not in {"127.0.0.1", "::1"}:
                pytest.fail("Network migrations require loopback PostgreSQL cyberlab_test and a non-superuser migration role.")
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
            create_first_admin(session, admin_username, "Network Test Administrator", "network-isolated-admin-password")
            hypervisor = Hypervisor(name="Network test provider", kind="vmware", available=False)
            session.add(hypervisor)
            session.flush()
            vm = VirtualMachine(hypervisor_id=hypervisor.id, identifier="isolated-network-test-vm", name="Network test VM")
            session.add(vm)
            session.flush()
            vm_id = vm.id
            session.commit()

        def override_session():
            with factory() as session:
                yield session

        application = create_app()
        application.dependency_overrides[get_session] = override_session
        with TestClient(application) as client:
            yield NetworkEnvironment(client, factory, runtime_engine, migration_engine, schema, admin_username, vm_id)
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


def _login(environment: NetworkEnvironment, username: str, password: str) -> dict[str, str]:
    response = environment.client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": response.json()["csrf_token"]}


def test_network_migration_types_permissions_and_least_privilege(network_environment: NetworkEnvironment) -> None:
    environment = network_environment
    with environment.migration_engine.connect() as connection:
        connection.exec_driver_sql(f'SET search_path TO "{environment.schema}"')
        types = connection.execute(
            text(
                "SELECT table_name,column_name,udt_name FROM information_schema.columns "
                "WHERE table_schema=:schema AND (table_name,column_name) IN "
                "(('networks','cidr'),('networks','gateway'),('ip_addresses','address'))"
            ),
            {"schema": environment.schema},
        ).all()
        assert {(table, column, data_type) for table, column, data_type in types} == {
            ("networks", "cidr", "cidr"), ("networks", "gateway", "inet"), ("ip_addresses", "address", "inet")
        }
        permission = connection.execute(
            text(
                "SELECT r.name FROM roles r JOIN role_permissions rp ON rp.role_id=r.id "
                "JOIN permissions p ON p.id=rp.permission_id WHERE p.code='networks:manage'"
            )
        ).scalars().all()
        assert set(permission) == {"admin", "operator"}
        for table in ("networks", "network_interfaces", "ip_addresses"):
            assert connection.scalar(
                text("SELECT has_table_privilege(:role,:table,'SELECT,INSERT,UPDATE,DELETE')"),
                {"role": TEST_URL.username, "table": f"{environment.schema}.{table}"},
            ) is True
        assert connection.scalar(
            text("SELECT has_schema_privilege(:role,:schema,'CREATE')"),
            {"role": TEST_URL.username, "schema": environment.schema},
        ) is False


def test_network_cidr_gateway_and_crud_guards(network_environment: NetworkEnvironment) -> None:
    environment = network_environment
    headers = _login(environment, environment.admin_username, "network-isolated-admin-password")
    created = environment.client.post(
        "/api/v1/networks",
        headers=headers,
        json={"name": "Isolated test subnet", "cidr": "192.0.2.0/24", "kind": "isolated", "gateway": "192.0.2.1"},
    )
    assert created.status_code == 201, created.text
    network_id = created.json()["id"]
    assert created.json()["cidr"] == "192.0.2.0/24"
    assert environment.client.post(
        "/api/v1/networks", headers=headers, json={"name": "Bad CIDR", "cidr": "192.0.2.8/24", "kind": "test"}
    ).status_code == 422
    assert environment.client.post(
        "/api/v1/networks", headers=headers, json={"name": "Bad gateway", "cidr": "192.0.2.0/24", "kind": "test", "gateway": "192.0.3.1"}
    ).status_code == 422
    duplicate = environment.client.post(
        "/api/v1/networks", headers=headers, json={"name": "Isolated test subnet", "cidr": "198.51.100.0/24", "kind": "test"}
    )
    assert duplicate.status_code == 409

    interface = environment.client.post(
        "/api/v1/interfaces", headers=headers, json={"vm_id": environment.vm_id, "network_id": network_id, "name": "eth0"}
    )
    assert interface.status_code == 201, interface.text
    renamed_interface = environment.client.patch(
        f"/api/v1/interfaces/{interface.json()['id']}", headers=headers, json={"name": "ens-test"}
    )
    assert renamed_interface.status_code == 200
    assert renamed_interface.json()["name"] == "ens-test"
    address = environment.client.post(
        "/api/v1/ip-addresses", headers=headers, json={"interface_id": interface.json()["id"], "address": "192.0.2.20"}
    )
    assert address.status_code == 201, address.text
    assert address.json()["cidr"] == "192.0.2.0/24"
    outside = environment.client.post(
        "/api/v1/ip-addresses", headers=headers, json={"interface_id": interface.json()["id"], "address": "192.0.3.20"}
    )
    assert outside.status_code == 422
    duplicate_ip = environment.client.post(
        "/api/v1/ip-addresses", headers=headers, json={"interface_id": interface.json()["id"], "address": "192.0.2.20"}
    )
    assert duplicate_ip.status_code == 409
    shrink = environment.client.patch(
        f"/api/v1/networks/{network_id}", headers=headers, json={"cidr": "192.0.2.0/28"}
    )
    assert shrink.status_code == 409
    assert environment.client.delete(f"/api/v1/networks/{network_id}", headers=headers).status_code == 409
    assert environment.client.delete(f"/api/v1/interfaces/{interface.json()['id']}", headers=headers).status_code == 409

    address_id = address.json()["id"]
    assert environment.client.patch(
        f"/api/v1/ip-addresses/{address_id}", headers=headers, json={"address": "192.0.2.21"}
    ).status_code == 200
    assert environment.client.delete(f"/api/v1/ip-addresses/{address_id}", headers=headers).status_code == 204
    assert environment.client.delete(f"/api/v1/interfaces/{interface.json()['id']}", headers=headers).status_code == 204
    changed = environment.client.patch(
        f"/api/v1/networks/{network_id}", headers=headers, json={"name": "Updated isolated subnet", "gateway": None}
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["gateway"] is None
    assert environment.client.delete(f"/api/v1/networks/{network_id}", headers=headers).status_code == 204

    ipv6_network = environment.client.post(
        "/api/v1/networks", headers=headers,
        json={"name": "IPv6 isolated test subnet", "cidr": "2001:db8:1::/64", "kind": "isolated", "gateway": "2001:db8:1::1"},
    )
    assert ipv6_network.status_code == 201, ipv6_network.text
    ipv6_interface = environment.client.post(
        "/api/v1/interfaces", headers=headers,
        json={"vm_id": environment.vm_id, "network_id": ipv6_network.json()["id"], "name": "eth1"},
    )
    assert ipv6_interface.status_code == 201, ipv6_interface.text
    ipv6_address = environment.client.post(
        "/api/v1/ip-addresses", headers=headers,
        json={"interface_id": ipv6_interface.json()["id"], "address": "2001:db8:1::20"},
    )
    assert ipv6_address.status_code == 201, ipv6_address.text
    assert environment.client.post(
        "/api/v1/ip-addresses", headers=headers,
        json={"interface_id": ipv6_interface.json()["id"], "address": "192.0.2.30"},
    ).status_code == 422
    assert environment.client.delete(f"/api/v1/ip-addresses/{ipv6_address.json()['id']}", headers=headers).status_code == 204
    assert environment.client.delete(f"/api/v1/interfaces/{ipv6_interface.json()['id']}", headers=headers).status_code == 204
    assert environment.client.delete(f"/api/v1/networks/{ipv6_network.json()['id']}", headers=headers).status_code == 204


def test_network_management_permission_is_separate_from_asset_management(network_environment: NetworkEnvironment) -> None:
    environment = network_environment
    admin_headers = _login(environment, environment.admin_username, "network-isolated-admin-password")
    roles = environment.client.get("/api/v1/roles", headers=admin_headers).json()["items"]
    operator_role = next(item for item in roles if item["name"] == "operator")
    viewer_role = next(item for item in roles if item["name"] == "viewer")
    operator = environment.client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "network-operator", "display_name": "Network Operator", "password": "network-operator-test-pass", "role_id": operator_role["id"]},
    )
    viewer = environment.client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "network-viewer", "display_name": "Network Viewer", "password": "network-viewer-test-pass", "role_id": viewer_role["id"]},
    )
    assert operator.status_code == viewer.status_code == 201
    operator_headers = _login(environment, "network-operator", "network-operator-test-pass")
    body = {"name": "Operator test subnet", "cidr": "198.51.100.0/24", "kind": "test"}
    operator_profile = environment.client.get("/api/v1/auth/me", headers=operator_headers)
    assert "networks:manage" in operator_profile.json()["permissions"]
    created = environment.client.post("/api/v1/networks", headers=operator_headers, json=body)
    assert created.status_code == 201, created.text
    assert environment.client.post(
        "/api/v1/inventory/assets", headers=operator_headers,
        json={"name": "Operator asset denied", "hostname": "operator-denied.lab", "asset_type": "server"},
    ).status_code == 403
    assert environment.client.post(
        "/api/v1/networks",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"name": "Operator without CSRF", "cidr": "203.0.113.0/24", "kind": "test"},
    ).status_code == 403
    viewer_headers = _login(environment, "network-viewer", "network-viewer-test-pass")
    assert environment.client.post("/api/v1/networks", headers=viewer_headers, json={**body, "name": "Viewer denied"}).status_code == 403


def test_network_mutations_are_audited(network_environment: NetworkEnvironment) -> None:
    environment = network_environment
    headers = _login(environment, environment.admin_username, "network-isolated-admin-password")
    created = environment.client.post(
        "/api/v1/networks", headers=headers, json={"name": "Audited test subnet", "cidr": "203.0.113.0/24", "kind": "test"}
    )
    assert created.status_code == 201
    network_id = created.json()["id"]
    assert environment.client.patch(
        f"/api/v1/networks/{network_id}", headers=headers, json={"kind": "documentation"}
    ).status_code == 200
    assert environment.client.delete(f"/api/v1/networks/{network_id}", headers=headers).status_code == 204
    with environment.factory() as session:
        actions = set(session.execute(
            text("SELECT action FROM audit_logs WHERE entity_type='network' AND entity_id=:id"), {"id": str(network_id)}
        ).scalars())
    assert actions == {"networks.create", "networks.update", "networks.delete"}
