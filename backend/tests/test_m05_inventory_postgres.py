"""M05 inventory, asset and durable-job acceptance on isolated PostgreSQL schemas."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier, Event
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.api.v1.auth import login_limiter
from app.api.v1.dependencies import get_session
from app.api.v1.hypervisors import get_hypervisor_service
from app.core.config import load_dotenv
from app.core.security import hash_password
from app.database.engine import create_engine_for_url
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
)
from app.main import create_app
from app.models.identity import AuditLog, Role, User
from app.models.inventory import (
    Asset,
    AssetTagLink,
    Hypervisor,
    InventorySyncRun,
    VirtualMachine,
    VirtualMachineAsset,
    VMJob,
)
from app.services.auth import create_first_admin
from app.services.hypervisors import HypervisorService
from app.services.inventory import InventoryConflictError, link_vm_asset, synchronize_inventory
from app.services.jobs import DEFAULT_VM_JOB_LEASE_SECONDS, VMJobWorker
from app.workers.inventory_reconciler import InventoryReconciler

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
    pytest.fail("TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are required; M05 tests must not be skipped.")
TEST_URL = make_url(TEST_DATABASE_URL)
MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_URL.database != "cyberlab_test" or MIGRATION_URL.database != "cyberlab_test":
    pytest.fail("M05 PostgreSQL tests may only use the dedicated cyberlab_test database.")
if TEST_URL.username == MIGRATION_URL.username:
    pytest.fail("M05 tests require distinct runtime and migration database roles.")


@dataclass
class M05Environment:
    client: TestClient
    application: FastAPI
    factory: sessionmaker[Session]
    runtime_engine: Engine
    migration_engine: Engine
    schema: str


@pytest.fixture(scope="module")
def m05_environment():
    backend = Path(__file__).resolve().parents[1]
    schema = f"m05_test_{uuid4().hex}"
    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m05-tests-migration")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m05-tests-runtime")
    os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
    os.environ["MIGRATION_SCHEMA"] = schema
    os.environ["CYBERLAB_RUNTIME_ROLE"] = TEST_URL.username or ""
    try:
        with runtime_engine.connect() as connection:
            database, is_superuser = connection.execute(
                text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
            ).one()
            if database != "cyberlab_test" or is_superuser:
                pytest.fail("M05 tests require the dedicated non-superuser runtime role.")
        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        migration_engine.dispose()

        @event.listens_for(runtime_engine, "connect")
        def set_test_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{schema}"')
                # A pool rollback on check-in would otherwise undo this SET;
                # commit the session-level search path before application work.
                dbapi_connection.commit()
            finally:
                cursor.close()

        runtime_engine.dispose()
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "head")
        factory = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
        with factory.begin() as session:
            create_first_admin(session, "m05admin", "M05 Test Administrator", "isolated-test-password")

        def override_session():
            with factory() as session:
                yield session

        application = create_app()
        application.dependency_overrides[get_session] = override_session
        with TestClient(application) as client:
            yield M05Environment(client, application, factory, runtime_engine, migration_engine, schema)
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


class FakeInventoryProvider:
    kind = ProviderKind.VIRTUALBOX

    def __init__(self, identifier: str, *, state: VMState = VMState.STOPPED) -> None:
        self.identity = VMIdentity(self.kind, identifier)
        self.name = "M05 isolated test VM"
        self.state = state
        self.complete = True
        self.include_observation = True
        self.fail_after_execute = False
        self.fail_discovery = False
        self.fail_discovery_after_execute = False
        self.ignore_graceful_shutdown = False
        self.calls: list[LifecycleAction] = []

    async def detect(self) -> ProviderInfo:
        return ProviderInfo(self.kind, True, "test-adapter", frozenset(Capability))

    async def discover(self) -> ProviderSnapshot:
        if self.fail_discovery:
            raise HypervisorError("provider_timeout")
        now = datetime.now(UTC)
        observations = (
            (Observation(self.identity, self.name, self.state, self.state.value, now),)
            if self.include_observation
            else ()
        )
        return ProviderSnapshot(self.kind, True, observations, now, self.complete)

    async def execute(
        self,
        _observation: Observation,
        action: LifecycleAction,
        *,
        before_dispatch: Callable[[], None] | None = None,
    ) -> None:
        if before_dispatch is not None:
            before_dispatch()
        self.calls.append(action)
        if action is LifecycleAction.GRACEFUL_SHUTDOWN and self.ignore_graceful_shutdown:
            return
        self.state = {
            LifecycleAction.START: VMState.RUNNING,
            LifecycleAction.GRACEFUL_SHUTDOWN: VMState.STOPPED,
            LifecycleAction.SUSPEND: VMState.SUSPENDED,
            LifecycleAction.RESUME: VMState.RUNNING,
        }[action]
        if self.fail_discovery_after_execute:
            self.fail_discovery = True
        if self.fail_after_execute:
            raise HypervisorError("provider_timeout")


class FakeVMwareInventoryProvider(FakeInventoryProvider):
    kind = ProviderKind.VMWARE


class BlockingDiscoveryProvider(FakeInventoryProvider):
    def __init__(self, identifier: str) -> None:
        super().__init__(identifier)
        self.discovery_entered = Event()
        self.release_discovery = Event()
        self.block_discovery = False

    async def discover(self) -> ProviderSnapshot:
        if self.block_discovery:
            self.discovery_entered.set()
            if not await asyncio.to_thread(self.release_discovery.wait, 15):
                raise HypervisorError("provider_timeout")
        return await super().discover()


def _login(environment: M05Environment) -> dict[str, str]:
    return _login_as(environment.client, "m05admin", "isolated-test-password")


def _login_as(client: TestClient, username: str, password: str) -> dict[str, str]:
    login_limiter.clear("testclient:ip")
    login_limiter.clear(f"testclient:account:{username}")
    response = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": response.json()["csrf_token"]}


def _discover_vm(environment: M05Environment, headers: dict[str, str], provider: FakeInventoryProvider) -> int:
    service = HypervisorService({provider.kind: provider})
    environment.application.dependency_overrides[get_hypervisor_service] = lambda: service
    response = environment.client.post("/api/v1/inventory/sync", headers=headers)
    assert response.status_code == 200, response.text
    listing = environment.client.get(
        "/api/v1/inventory/vms",
        params={"search": provider.name, "provider": provider.kind.value, "sort": "last_seen", "order": "desc"},
    )
    assert listing.status_code == 200, listing.text
    row = next(item for item in listing.json()["items"] if item["identifier"] == provider.identity.external_id)
    return row["id"]


def test_m05_sync_preserves_managed_metadata_and_partial_state(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    with m05_environment.factory() as session:
        assert list(session.scalars(select(Hypervisor.kind)).all()) == ["virtualbox"]
    dashboard = m05_environment.client.get("/api/v1/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["vms"]["total"] >= 1
    assert dashboard.json()["vms"]["stale"] == 0

    updated = m05_environment.client.patch(
        f"/api/v1/inventory/vms/{vm_id}/metadata",
        headers=headers,
        json={"display_name": "Owner label", "criticality": "high", "cpu_cores": 6},
    )
    assert updated.status_code == 200

    provider.name = "Provider name changed"
    provider.state = VMState.RUNNING
    same_vm_id = _discover_vm(m05_environment, headers, provider)
    assert same_vm_id == vm_id
    with m05_environment.factory() as session:
        assert session.scalar(select(VirtualMachine.id).where(VirtualMachine.identifier == provider.identity.external_id)) == vm_id
    detail = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert detail["name"] == "Provider name changed"
    assert detail["display_name"] == "Owner label"
    assert detail["criticality"] == "high"
    assert detail["cpu_cores"] == 6
    assert detail["observed_status"] == "running"

    last_seen = detail["last_seen_at"]
    provider.complete = False
    provider.include_observation = False
    partial = m05_environment.client.post("/api/v1/inventory/sync", headers=headers)
    assert partial.status_code == 200
    detail = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert detail["stale"] is False
    assert detail["observed_status"] == "running"
    assert detail["last_seen_at"] == last_seen

    provider.complete = True
    m05_environment.client.post("/api/v1/inventory/sync", headers=headers)
    detail = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert detail["stale"] is True
    assert detail["observed_status"] == "running"
    stale_dashboard = m05_environment.client.get("/api/v1/dashboard")
    assert stale_dashboard.status_code == 200
    assert stale_dashboard.json()["vms"] == {
        "total": 1,
        "running": 1,
        "stopped": 0,
        "paused": 0,
        "suspended": 0,
        "transitioning": 0,
        "unknown": 0,
        "unavailable": 0,
        "stale": 1,
        "linked": 0,
        "unlinked": 1,
    }
    with m05_environment.factory() as session:
        assert session.scalar(select(InventorySyncRun).where(InventorySyncRun.provider == "virtualbox")) is not None


def test_m05_concurrent_inventory_syncs_keep_one_provider_identity(m05_environment: M05Environment) -> None:
    provider = FakeInventoryProvider(f"m05-concurrent-sync-{uuid4()}")
    discovery = asyncio.run(HypervisorService({ProviderKind.VIRTUALBOX: provider}).discover())
    barrier = Barrier(3)

    def sync_once(index: int) -> list[dict[str, object]]:
        barrier.wait(timeout=10)
        with m05_environment.factory() as session:
            actor = session.scalar(select(User).where(User.username == "m05admin"))
            assert actor is not None
            return synchronize_inventory(session, discovery, actor, f"m05-concurrent-{index}-{uuid4()}")

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(sync_once, index) for index in range(2)]
        barrier.wait(timeout=10)
        results = [future.result(timeout=15) for future in futures]

    assert all(
        any(item["provider"] == "virtualbox" and item["status"] == "succeeded" for item in result)
        for result in results
    )
    with m05_environment.factory() as session:
        matches = list(
            session.scalars(select(VirtualMachine).where(VirtualMachine.identifier == provider.identity.external_id))
        )
        assert len(matches) == 1


def test_m05_asset_crud_identity_mapping_and_archive_retention(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    created = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={
            "name": "Asset One",
            "hostname": "Managed-Host.lab",
            "ip_address": "2001:db8::10",
            "asset_type": "server",
            "criticality": "medium",
        },
    )
    assert created.status_code == 201, created.text
    asset = created.json()
    valid_ipv4 = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "IPv4 validation", "ip_address": "192.0.2.17", "asset_type": "server"},
    )
    assert valid_ipv4.status_code == 201, valid_ipv4.text
    invalid_ip = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "Invalid IP", "ip_address": "999.0.0.1", "asset_type": "server"},
    )
    assert invalid_ip.status_code == 422
    duplicate = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "Duplicate", "hostname": "managed-host.lab", "asset_type": "server"},
    )
    assert duplicate.status_code == 409
    no_identity = m05_environment.client.post(
        "/api/v1/inventory/assets", headers=headers, json={"name": "Invalid", "asset_type": "server"}
    )
    assert no_identity.status_code == 422
    mass_assignment = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "Invalid", "hostname": "mass.lab", "asset_type": "server", "archived_at": "2026-01-01"},
    )
    assert mass_assignment.status_code == 422
    invalid_owner = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "Invalid owner", "hostname": "owner.lab", "asset_type": "server", "owner_id": 99999999},
    )
    assert invalid_owner.status_code == 404

    changed = m05_environment.client.patch(
        f"/api/v1/inventory/assets/{asset['id']}", headers=headers, json={"criticality": "critical"}
    )
    assert changed.status_code == 200
    link = m05_environment.client.post(f"/api/v1/inventory/vms/{vm_id}/asset/{asset['id']}", headers=headers)
    assert link.status_code == 200
    assert link.json()["asset"]["id"] == asset["id"]

    second_provider = FakeInventoryProvider(f"m05-{uuid4()}")
    second_vm_id = _discover_vm(m05_environment, headers, second_provider)
    conflicting_link = m05_environment.client.post(
        f"/api/v1/inventory/vms/{second_vm_id}/asset/{asset['id']}", headers=headers
    )
    assert conflicting_link.status_code == 409
    invalid_link = m05_environment.client.post(
        f"/api/v1/inventory/vms/99999999/asset/{asset['id']}", headers=headers
    )
    assert invalid_link.status_code == 404

    archived = m05_environment.client.delete(f"/api/v1/inventory/assets/{asset['id']}", headers=headers)
    assert archived.status_code == 204
    linked_after_archive = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert linked_after_archive["asset"]["id"] == asset["id"]
    listing = m05_environment.client.get("/api/v1/inventory/assets").json()
    assert asset["id"] not in {item["id"] for item in listing["items"]}
    unlinked = m05_environment.client.delete(f"/api/v1/inventory/vms/{vm_id}/asset", headers=headers)
    assert unlinked.status_code == 200
    assert unlinked.json()["asset"] is None
    assert m05_environment.client.delete(
        f"/api/v1/inventory/assets/{valid_ipv4.json()['id']}", headers=headers
    ).status_code == 204
    with m05_environment.factory() as session:
        retained = session.get(Asset, asset["id"])
        assert retained is not None and retained.archived_at is not None
        assert session.get(VirtualMachine, vm_id) is not None
        assert session.get(VirtualMachineAsset, vm_id) is None
        assert session.scalar(select(InventorySyncRun).where(InventorySyncRun.request_id.is_not(None))) is not None
        actions = set(session.scalars(select(AuditLog.action).where(AuditLog.entity_type.in_(("asset", "virtual_machine")))))
        assert {"assets.create", "assets.update", "assets.archive", "inventory.vm_asset.link", "inventory.vm_asset.unlink"} <= actions


def test_m05_vm_api_pagination_filters_and_authentication(m05_environment: M05Environment) -> None:
    with TestClient(m05_environment.application) as anonymous:
        assert anonymous.get("/api/v1/inventory/vms").status_code == 401
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-vm-api-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    page = m05_environment.client.get("/api/v1/inventory/vms?page=1&page_size=1&sort=last_seen&order=desc")
    assert page.status_code == 200
    assert page.json()["page_size"] == 1
    assert any(item["id"] == vm_id for item in page.json()["items"])
    assert m05_environment.client.get("/api/v1/inventory/vms?page=0").status_code == 422
    assert m05_environment.client.get("/api/v1/inventory/vms?provider=other").status_code == 422
    assert m05_environment.client.get("/api/v1/inventory/vms?sort=filesystem").status_code == 422
    assert m05_environment.client.get("/api/v1/inventory/vms/99999999").status_code == 404
    empty = m05_environment.client.get(f"/api/v1/inventory/vms?search=absent-{uuid4()}")
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    assert empty.json()["total"] == 0


def test_m05_vm_unregister_archives_only_cyberlab_record_and_blocks_active_jobs(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-unregister-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    with m05_environment.factory.begin() as session:
        actor = session.scalar(select(User).where(User.username == "m05admin"))
        assert actor is not None
        session.add(
            VMJob(
                vm_id=vm_id,
                actor_id=actor.id,
                action="start",
                status="queued",
                attempt_count=0,
                request_id=f"active-job-{uuid4()}",
            )
        )
    conflict = m05_environment.client.delete(f"/api/v1/inventory/vms/{vm_id}", headers=headers)
    assert conflict.status_code == 409
    with m05_environment.factory.begin() as session:
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None and vm.archived_at is None
        active_failure = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "inventory.vm.unregister",
                AuditLog.entity_id == str(vm_id),
                AuditLog.result == "failure",
            )
        )
        assert active_failure is not None
        job = session.scalar(select(VMJob).where(VMJob.vm_id == vm_id))
        assert job is not None
        job.status = "cancelled"
        job.finished_at = datetime.now(UTC)

    unregistered = m05_environment.client.delete(f"/api/v1/inventory/vms/{vm_id}", headers=headers)
    assert unregistered.status_code == 204
    assert m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").status_code == 404
    listing = m05_environment.client.get("/api/v1/inventory/vms").json()
    assert vm_id not in {item["id"] for item in listing["items"]}
    with m05_environment.factory() as session:
        retained = session.get(VirtualMachine, vm_id)
        assert retained is not None and retained.archived_at is not None
        success = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "inventory.vm.unregister",
                AuditLog.entity_id == str(vm_id),
                AuditLog.result == "success",
            )
        )
        assert success is not None
        assert success.details_json == {"changed_fields": ["archived_at"], "provider_unchanged": True}
    assert m05_environment.client.delete(f"/api/v1/inventory/vms/{vm_id}", headers=headers).status_code == 404

    with m05_environment.factory.begin() as session:
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer_role is not None
        viewer = User(
            username=f"m05-unregister-viewer-{uuid4().hex[:8]}",
            password_hash=hash_password("viewer-test-password"),
            display_name="Read Only Viewer",
            role_id=viewer_role.id,
            active=True,
        )
        session.add(viewer)
        viewer_username = viewer.username
    login_limiter.clear("testclient:ip")
    login_limiter.clear(f"testclient:account:{viewer_username}")
    with TestClient(m05_environment.application) as viewer_client:
        login = viewer_client.post(
            "/api/v1/auth/login",
            headers={"Origin": "http://127.0.0.1:5173"},
            json={"username": viewer_username, "password": "viewer-test-password"},
        )
        assert login.status_code == 200
        denied = viewer_client.delete(
            f"/api/v1/inventory/vms/{vm_id}",
            headers={"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": login.json()["csrf_token"]},
        )
        assert denied.status_code == 403


def test_m05_inventory_reconciler_uses_bounded_backoff(m05_environment: M05Environment) -> None:
    provider = FakeInventoryProvider(f"m05-reconciler-{uuid4()}")
    provider.complete = False
    reconciler = InventoryReconciler(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}),
        interval_seconds=15,
    )
    assert [reconciler.next_delay(False)] == [15]
    delays = []
    for _ in range(5):
        assert asyncio.run(reconciler.run_once()) is False
        delays.append(reconciler.next_delay(False))
    assert delays == [30, 60, 120, 240, 240]
    with pytest.raises(ValueError, match="between 15 and 300"):
        InventoryReconciler(m05_environment.factory, HypervisorService({}), interval_seconds=14)


def test_m05_jobs_are_durable_idempotent_and_worker_rechecks_authorization(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    # A VM can be operated under vm:operate regardless of its optional asset link.
    vm_record = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}")
    assert vm_record.status_code == 200
    assert vm_record.json()["asset"] is None
    key = f"start-{uuid4()}"
    response = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}",
        headers={**headers, "Idempotency-Key": key},
        json={"action": "start"},
    )
    assert response.status_code == 202, response.text
    job = response.json()
    duplicate = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}",
        headers={**headers, "Idempotency-Key": key},
        json={"action": "start"},
    )
    # A missing key from the public response is intentional; the active target
    # check still returns the queued same-action job without creating a copy.
    assert duplicate.status_code == 202
    assert duplicate.json()["id"] == job["id"]
    conflict = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "graceful_shutdown"}
    )
    assert conflict.status_code == 409
    jobs = m05_environment.client.get("/api/v1/jobs").json()
    assert job["id"] in {item["id"] for item in jobs["items"]}

    service = HypervisorService({ProviderKind.VIRTUALBOX: provider})
    worker = VMJobWorker(m05_environment.factory, service)
    assert asyncio.run(worker.run_once()) is True
    completed = m05_environment.client.get(f"/api/v1/jobs/{job['id']}")
    assert completed.status_code == 200
    assert completed.json()["status"] == "succeeded"
    assert completed.json()["attempt_count"] == 1
    assert provider.calls == [LifecycleAction.START]
    refreshed_vm = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert refreshed_vm["observed_status"] == "running"
    assert refreshed_vm["raw_state"] == "running"
    assert refreshed_vm["stale"] is False

    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}",
        headers={**headers, "Idempotency-Key": f"cancel-{uuid4()}"},
        json={"action": "graceful_shutdown"},
    )
    assert queued.status_code == 202
    cancelled = m05_environment.client.post(f"/api/v1/jobs/{queued.json()['id']}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    viewer_id: int
    with m05_environment.factory.begin() as session:
        viewer = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer is not None
        user = User(
            username=f"worker-viewer-{uuid4().hex[:8]}",
            password_hash=hash_password("not-used-in-test-password"),
            display_name="Read only worker test",
            role_id=viewer.id,
            active=True,
        )
        session.add(user)
        session.flush()
        viewer_id = user.id
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None
        vm.observed_status = "stopped"
        vm.stale = False
        vm.observed_at = datetime.now(UTC)
        denied_job = VMJob(
            vm_id=vm_id,
            actor_id=viewer_id,
            action="start",
            status="queued",
            attempt_count=0,
            request_id=f"worker-denial-{uuid4()}",
            state_before="stopped",
        )
        session.add(denied_job)
        session.flush()
        denied_job_id = denied_job.id
    provider.calls.clear()
    assert asyncio.run(worker.run_once()) is True
    denied = m05_environment.client.get(f"/api/v1/jobs/{denied_job_id}").json()
    assert denied["status"] == "failed"
    assert denied["error_code"] == "authorization_revoked"
    assert provider.calls == []

    with m05_environment.factory.begin() as session:
        uncertain_job = VMJob(
            vm_id=vm_id,
            actor_id=viewer_id,
            action="start",
            status="running",
            attempt_count=1,
            request_id=f"worker-expired-{uuid4()}",
            state_before="stopped",
            started_at=datetime.now(UTC) - timedelta(minutes=2),
            lease_expires_at=datetime.now(UTC) - timedelta(minutes=1),
        )
        session.add(uncertain_job)
        session.flush()
        uncertain_job_id = uncertain_job.id
    assert asyncio.run(worker.run_once()) is False
    uncertain = m05_environment.client.get(f"/api/v1/jobs/{uncertain_job_id}").json()
    assert uncertain["status"] == "uncertain"
    assert uncertain["attempt_count"] == 1
    assert uncertain["finished_at"] is not None
    assert provider.calls == []
    with m05_environment.factory() as session:
        expired_row = session.get(VMJob, uncertain_job_id)
        refreshed_vm = session.get(VirtualMachine, vm_id)
        assert expired_row is not None and expired_row.lease_expires_at is None
        assert refreshed_vm is not None and refreshed_vm.stale is True
        assert session.scalar(
            select(AuditLog).where(
                AuditLog.action == "vm.job.lease_expired",
                AuditLog.entity_id == str(uncertain_job_id),
            )
        ) is not None


def test_m05_job_and_session_persist_across_application_recreation(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-restart-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202, queued.text
    job_id = queued.json()["id"]
    cancelled = m05_environment.client.post(f"/api/v1/jobs/{job_id}/cancel", headers=headers)
    assert cancelled.status_code == 200

    restarted_application = create_app()

    def override_session():
        with m05_environment.factory() as session:
            yield session

    restarted_application.dependency_overrides[get_session] = override_session
    with TestClient(restarted_application) as restarted_client:
        restarted_client.cookies.update(m05_environment.client.cookies)
        job = restarted_client.get(f"/api/v1/jobs/{job_id}")
        assert job.status_code == 200
        assert job.json()["status"] == "cancelled"


def test_m05_worker_refuses_stale_persisted_observation(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-stale-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202, queued.text
    with m05_environment.factory.begin() as session:
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None
        vm.stale = True
    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}),
    )
    assert asyncio.run(worker.run_once()) is True
    result = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert result["status"] == "failed"
    assert result["error_code"] == "stale_provider_observation"
    assert provider.calls == []


def test_m05_worker_lease_covers_graceful_restart_envelope(m05_environment: M05Environment) -> None:
    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: FakeInventoryProvider(f"m05-lease-{uuid4()}")}),
    )

    # Restart can dispatch two bounded CLI commands around a 60-second positive
    # stopped-state wait, with additional provider discovery and verification.
    assert worker.lease_seconds == DEFAULT_VM_JOB_LEASE_SECONDS
    assert worker.lease_seconds >= 2 * 90 + 60 + 30


def test_m05_worker_refuses_provider_state_change_before_dispatch(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-state-changed-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202, queued.text
    provider.state = VMState.RUNNING

    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}),
    )
    assert asyncio.run(worker.run_once()) is True
    result = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert result["status"] == "failed"
    assert result["error_code"] == "state_changed_before_dispatch"
    assert provider.calls == []


def test_m05_worker_rechecks_authorization_after_provider_discovery(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = BlockingDiscoveryProvider(f"m05-revocation-race-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)

    actor_id: int
    original_role_id: int
    with m05_environment.factory.begin() as session:
        actor = session.scalar(select(User).where(User.username == "m05admin"))
        viewer = session.scalar(select(Role).where(Role.name == "viewer"))
        assert actor is not None and viewer is not None
        assert any(permission.code == "vm:operate" for permission in actor.role.permissions)
        actor_id = actor.id
        original_role_id = actor.role_id
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None and not vm.stale and vm.observed_status == "stopped"
        queued = VMJob(
            vm_id=vm_id,
            actor_id=actor_id,
            action="start",
            status="queued",
            attempt_count=0,
            request_id=f"worker-revocation-race-{uuid4()}",
            state_before="stopped",
        )
        session.add(queued)
        session.flush()
        job_id = queued.id

    provider.block_discovery = True
    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}),
    )
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(lambda: asyncio.run(worker.run_once()))
            assert provider.discovery_entered.wait(timeout=10), "worker did not reach provider discovery"
            with m05_environment.factory.begin() as session:
                actor = session.get(User, actor_id)
                viewer = session.scalar(select(Role).where(Role.name == "viewer"))
                assert actor is not None and viewer is not None
                actor.role_id = viewer.id
            provider.release_discovery.set()
            assert future.result(timeout=20) is True
    finally:
        provider.release_discovery.set()
        with m05_environment.factory.begin() as session:
            actor = session.get(User, actor_id)
            if actor is not None:
                actor.role_id = original_role_id

    assert provider.calls == []
    with m05_environment.factory() as session:
        job = session.get(VMJob, job_id)
        assert job is not None
        assert job.status == "failed"
        assert job.error_code == "authorization_revoked"
        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "vm.job.complete",
                AuditLog.entity_id == str(job_id),
            )
        )
        assert audit is not None
        assert audit.result == "failed"
        assert isinstance(audit.details_json, dict)
        assert audit.details_json.get("error_code") == "authorization_revoked"


def test_m05_unlinked_vmware_can_queue_start_when_authorized(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeVMwareInventoryProvider(f"m05-vmware-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)

    vm_record = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}")
    assert vm_record.status_code == 200
    assert vm_record.json()["provider"] == "vmware"
    assert vm_record.json()["observed_status"] == "stopped"
    assert vm_record.json()["asset"] is None

    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202, queued.text
    assert queued.json()["action"] == "start"
    assert queued.json()["status"] == "queued"
    cancelled = m05_environment.client.post(
        f"/api/v1/jobs/{queued.json()['id']}/cancel", headers=headers
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_m05_concurrent_submissions_create_one_job(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-concurrent-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)

    def submit():
        return m05_environment.client.post(
            f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(lambda _: submit(), range(2)))
    assert [response.status_code for response in responses] == [202, 202]
    assert responses[0].json()["id"] == responses[1].json()["id"]
    with m05_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(VMJob).where(VMJob.vm_id == vm_id)) == 1
    cancelled = m05_environment.client.post(
        f"/api/v1/jobs/{responses[0].json()['id']}/cancel", headers=headers
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_m05_concurrent_workers_claim_one_job_once(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-worker-claim-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202, queued.text

    workers = [
        VMJobWorker(m05_environment.factory, HypervisorService({ProviderKind.VIRTUALBOX: provider}))
        for _ in range(2)
    ]
    barrier = Barrier(3)

    def run_worker(worker: VMJobWorker) -> bool:
        barrier.wait(timeout=10)
        return asyncio.run(worker.run_once())

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_worker, worker) for worker in workers]
        barrier.wait(timeout=10)
        outcomes = [future.result(timeout=20) for future in futures]

    assert sorted(outcomes) == [False, True]
    assert provider.calls == [LifecycleAction.START]
    completed = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}")
    assert completed.status_code == 200
    assert completed.json()["status"] == "succeeded"


def test_m05_dispatched_timeout_is_uncertain_and_never_replayed(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-timeout-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202
    provider.fail_after_execute = True
    worker = VMJobWorker(m05_environment.factory, HypervisorService({ProviderKind.VIRTUALBOX: provider}))
    assert asyncio.run(worker.run_once()) is True
    result = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert result["status"] == "uncertain"
    assert result["error_code"] == "provider_timeout"
    assert result["attempt_count"] == 1
    assert result["result"]["phase"] == "provider_command_timeout"
    assert "uncertain" in result["human_result"].lower()
    assert "no automatic retry" in result["human_result"].lower()
    assert provider.calls == [LifecycleAction.START]
    assert asyncio.run(worker.run_once()) is False
    assert provider.calls == [LifecycleAction.START]

    refreshed = m05_environment.client.post("/api/v1/inventory/sync", headers=headers)
    assert refreshed.status_code == 200, refreshed.text
    reconciled_job = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    reconciled_vm = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert reconciled_job["status"] == "uncertain"
    assert reconciled_job["error_code"] == "provider_timeout"
    assert reconciled_job["state_after"] is None
    assert reconciled_job["attempt_count"] == 1
    assert reconciled_vm["observed_status"] == "running"
    assert reconciled_vm["stale"] is False
    assert provider.calls == [LifecycleAction.START]


def test_m05_uncertain_job_can_be_closed_unconfirmed_after_fresh_provider_observation(
    m05_environment: M05Environment,
) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-manual-reconcile-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    finished_at = datetime.now(UTC) - timedelta(minutes=5)
    with m05_environment.factory.begin() as session:
        actor = session.scalar(select(User).where(User.username == "m05admin"))
        vm = session.get(VirtualMachine, vm_id)
        assert actor is not None and vm is not None
        vm.observed_status = "suspended"
        vm.capabilities_json = ["discover", "resume"]
        vm.observed_at = finished_at - timedelta(minutes=1)
        vm.stale = False
        job = VMJob(
            vm_id=vm_id,
            actor_id=actor.id,
            action="start",
            status="uncertain",
            attempt_count=1,
            request_id=f"worker-uncertain-{uuid4()}",
            state_before="stopped",
            error_code="provider_timeout",
            result_json={"phase": "provider_command_timeout"},
            started_at=finished_at - timedelta(seconds=10),
            finished_at=finished_at,
        )
        session.add(job)
        session.flush()
        job_id = job.id

    missing_acknowledgement = m05_environment.client.post(
        f"/api/v1/jobs/{job_id}/resolve-unconfirmed",
        headers=headers,
        json={},
    )
    assert missing_acknowledgement.status_code == 422

    blocked = m05_environment.client.post(
        f"/api/v1/jobs/{job_id}/resolve-unconfirmed",
        headers=headers,
        json={"acknowledge_unconfirmed": True},
    )
    assert blocked.status_code == 409
    assert "concrete provider observation" in blocked.json()["message"].lower()
    assert m05_environment.client.get(f"/api/v1/jobs/{job_id}").json()["status"] == "uncertain"
    assert provider.calls == []

    with m05_environment.factory.begin() as session:
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None and vm.hypervisor_id is not None
        vm.observed_at = datetime.now(UTC)
        provider_record = session.get(Hypervisor, vm.hypervisor_id)
        assert provider_record is not None
        provider_record.available = False
    unavailable = m05_environment.client.post(
        f"/api/v1/jobs/{job_id}/resolve-unconfirmed",
        headers=headers,
        json={"acknowledge_unconfirmed": True},
    )
    assert unavailable.status_code == 409
    assert m05_environment.client.get(f"/api/v1/jobs/{job_id}").json()["status"] == "uncertain"

    with m05_environment.factory.begin() as session:
        vm = session.get(VirtualMachine, vm_id)
        assert vm is not None and vm.hypervisor_id is not None
        vm.observed_at = datetime.now(UTC)
        provider_record = session.get(Hypervisor, vm.hypervisor_id)
        assert provider_record is not None
        provider_record.available = True
    closed = m05_environment.client.post(
        f"/api/v1/jobs/{job_id}/resolve-unconfirmed",
        headers=headers,
        json={"acknowledge_unconfirmed": True},
    )
    assert closed.status_code == 200, closed.text
    body = closed.json()
    assert body["status"] == "failed"
    assert body["error_code"] == "operator_closed_unconfirmed"
    assert body["state_after"] is None
    assert body["attempt_count"] == 1
    assert body["result"]["phase"] == "provider_command_timeout"
    assert body["result"]["operator_resolution"]["completion_confirmed"] is False
    assert body["result"]["operator_resolution"]["observed_status"] == "suspended"
    assert "completion remains unconfirmed" in body["human_result"].lower()
    assert provider.calls == []

    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "resume"}
    )
    assert queued.status_code == 202, queued.text
    cancelled = m05_environment.client.post(
        f"/api/v1/jobs/{queued.json()['id']}/cancel", headers=headers, json={}
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert provider.calls == []

    with m05_environment.factory() as session:
        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "vm.job.resolve_unconfirmed",
                AuditLog.entity_id == str(job_id),
            )
        )
        assert audit is not None
        assert audit.result == "unconfirmed"
        audit_details = audit.details_json
        assert isinstance(audit_details, dict)
        assert audit_details["completion_confirmed"] is False


def test_m05_pre_dispatch_inventory_timeout_sends_no_lifecycle_command(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-predispatch-timeout-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202
    provider.fail_discovery = True
    worker = VMJobWorker(m05_environment.factory, HypervisorService({ProviderKind.VIRTUALBOX: provider}))
    assert asyncio.run(worker.run_once()) is True
    result = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert result["status"] == "failed"
    assert result["error_code"] == "incomplete_inventory"
    assert provider.calls == []


def test_m05_state_verification_uncertain_job_is_read_only_reconciled(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-state-verification-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202
    provider.fail_discovery_after_execute = True
    worker = VMJobWorker(m05_environment.factory, HypervisorService({ProviderKind.VIRTUALBOX: provider}))
    assert asyncio.run(worker.run_once()) is True
    job_id = queued.json()["id"]
    uncertain = m05_environment.client.get(f"/api/v1/jobs/{job_id}").json()
    assert uncertain["status"] == "uncertain"
    assert uncertain["error_code"] == "state_verification_pending"
    assert uncertain["result"]["phase"] == "state_verification"
    assert provider.calls == [LifecycleAction.START]
    assert asyncio.run(worker.run_once()) is False
    provider.fail_discovery = False

    refresh = m05_environment.client.post("/api/v1/inventory/sync", headers=headers)
    assert refresh.status_code == 200, refresh.text
    reconciled_job = m05_environment.client.get(f"/api/v1/jobs/{job_id}").json()
    reconciled_vm = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()
    assert reconciled_job["status"] == "uncertain"
    assert reconciled_job["error_code"] == "state_verification_pending"
    assert reconciled_job["state_after"] == uncertain["state_after"]
    assert reconciled_vm["observed_status"] == "running"
    assert reconciled_vm["stale"] is False
    assert provider.calls == [LifecycleAction.START]


def test_m05_database_outage_after_dispatch_recovers_without_replay(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-db-outage-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "start"}
    )
    assert queued.status_code == 202
    fail_next_commit = True

    def simulate_outage_after_dispatch(_session: Session) -> None:
        nonlocal fail_next_commit
        if fail_next_commit and provider.calls:
            fail_next_commit = False
            raise RuntimeError("isolated database outage after external dispatch")

    worker = VMJobWorker(m05_environment.factory, HypervisorService({ProviderKind.VIRTUALBOX: provider}))
    event.listen(Session, "before_commit", simulate_outage_after_dispatch)
    try:
        with pytest.raises(RuntimeError, match="isolated database outage"):
            asyncio.run(worker.run_once())
    finally:
        event.remove(Session, "before_commit", simulate_outage_after_dispatch)

    job_id = queued.json()["id"]
    with m05_environment.factory.begin() as session:
        job = session.get(VMJob, job_id)
        assert job is not None and job.status == "running" and job.attempt_count == 1
        job.lease_expires_at = datetime.now(UTC) - timedelta(seconds=1)
    assert asyncio.run(worker.run_once()) is False
    recovered = m05_environment.client.get(f"/api/v1/jobs/{job_id}").json()
    assert recovered["status"] == "uncertain"
    assert recovered["error_code"] == "worker_lease_expired"
    assert recovered["attempt_count"] == 1
    assert provider.calls == [LifecycleAction.START]


def test_m05_vm_asset_creation_linking_and_unlinking_round_trip(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    vm_provider = FakeVMwareInventoryProvider(f"m05-from-vm-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, vm_provider)

    created = m05_environment.client.post(
        f"/api/v1/inventory/vms/{vm_id}/asset",
        headers=headers,
        json={"asset_type": "server", "criticality": "unknown"},
    )
    assert created.status_code == 201, created.text
    asset = created.json()
    asset_id = asset["id"]
    assert asset["registration_source"] == "virtual_machine"
    assert asset["hostname"] is None and asset["ip_address"] is None
    assert asset["linked_vm_id"] == vm_id
    assert asset["linked_vm"]["id"] == vm_id
    assert asset["linked_vm"]["identifier"] == vm_provider.identity.external_id
    assert asset["linked_vm"]["cpu_cores"] is None
    assert asset["linked_vm"]["ram_mb"] is None
    assert asset["linked_vm"]["disk_gb"] is None

    asset_detail = m05_environment.client.get(f"/api/v1/inventory/assets/{asset_id}")
    assert asset_detail.status_code == 200
    assert asset_detail.json()["linked_vm"]["provider"] == "vmware"
    vm_detail = m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}")
    assert vm_detail.status_code == 200
    assert vm_detail.json()["asset"]["id"] == asset_id

    duplicate = m05_environment.client.post(
        f"/api/v1/inventory/vms/{vm_id}/asset",
        headers=headers,
        json={"asset_type": "server"},
    )
    assert duplicate.status_code == 409

    existing_vm_provider = FakeInventoryProvider(f"m05-existing-link-{uuid4()}")
    existing_vm_id = _discover_vm(m05_environment, headers, existing_vm_provider)
    manual_asset = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": f"M05 manual {uuid4()}", "hostname": f"m05-{uuid4().hex}.lab", "asset_type": "server"},
    )
    assert manual_asset.status_code == 201, manual_asset.text
    manual_asset_id = manual_asset.json()["id"]
    linked = m05_environment.client.post(
        f"/api/v1/inventory/vms/{existing_vm_id}/asset/{manual_asset_id}",
        headers=headers,
        json={},
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["asset"]["id"] == manual_asset_id
    assert m05_environment.client.get(f"/api/v1/inventory/assets/{manual_asset_id}").json()["linked_vm_id"] == existing_vm_id

    unlink = m05_environment.client.delete(
        f"/api/v1/inventory/vms/{existing_vm_id}/asset", headers=headers
    )
    assert unlink.status_code == 200, unlink.text
    assert unlink.json()["asset"] is None
    manual_after_unlink = m05_environment.client.get(f"/api/v1/inventory/assets/{manual_asset_id}")
    assert manual_after_unlink.status_code == 200
    assert manual_after_unlink.json()["linked_vm_id"] is None

    with m05_environment.factory() as session:
        assert session.get(Asset, asset_id) is not None
        assert session.get(Asset, manual_asset_id) is not None
        assert session.scalar(select(func.count()).select_from(VirtualMachineAsset).where(VirtualMachineAsset.vm_id == vm_id)) == 1
        assert session.scalar(select(func.count()).select_from(VirtualMachineAsset).where(VirtualMachineAsset.vm_id == existing_vm_id)) == 0


def test_m05_asset_from_vm_rolls_back_when_link_insert_fails(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-rollback-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    schema = m05_environment.schema
    engine = m05_environment.migration_engine
    asset_name = f"Rollback {uuid4()}"
    with engine.begin() as connection:
        connection.exec_driver_sql(f'SET search_path TO "{schema}"')
        connection.exec_driver_sql(
            "CREATE FUNCTION reject_m05_asset_link() RETURNS trigger LANGUAGE plpgsql AS "
            "$$ BEGIN RAISE EXCEPTION 'isolated link failure' USING ERRCODE='23503'; END; $$"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER reject_m05_asset_link BEFORE INSERT ON vm_assets "
            "FOR EACH ROW EXECUTE FUNCTION reject_m05_asset_link()"
        )
    try:
        response = m05_environment.client.post(
            f"/api/v1/inventory/vms/{vm_id}/asset",
            headers=headers,
            json={"name": asset_name, "asset_type": "server"},
        )
        assert response.status_code == 409
        with m05_environment.factory() as session:
            assert session.scalar(select(func.count()).select_from(Asset).where(Asset.name == asset_name)) == 0
            assert session.scalar(select(func.count()).select_from(VirtualMachineAsset).where(VirtualMachineAsset.vm_id == vm_id)) == 0
            failure_audits = session.scalar(
                select(func.count()).select_from(AuditLog).where(AuditLog.action == "inventory.vm_asset.create.failure")
            )
            assert int(failure_audits or 0) >= 1
    finally:
        with engine.begin() as connection:
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            connection.exec_driver_sql("DROP TRIGGER IF EXISTS reject_m05_asset_link ON vm_assets")
            connection.exec_driver_sql("DROP FUNCTION IF EXISTS reject_m05_asset_link()")


def test_m05_concurrent_asset_linking_keeps_one_to_one_integrity(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    providers = [FakeInventoryProvider(f"m05-link-race-{uuid4()}") for _ in range(2)]
    vm_ids = [_discover_vm(m05_environment, headers, provider) for provider in providers]
    asset_response = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": f"M05 race asset {uuid4()}", "hostname": f"race-{uuid4().hex}.lab", "asset_type": "server"},
    )
    assert asset_response.status_code == 201
    asset_id = asset_response.json()["id"]
    barrier = Barrier(2)

    def attempt_link(vm_id: int) -> bool:
        with m05_environment.factory() as session:
            actor = session.scalar(select(User).where(User.username == "m05admin"))
            assert actor is not None
            barrier.wait(timeout=10)
            try:
                link_vm_asset(session, actor, vm_id, asset_id, f"race-{vm_id}")
                return True
            except InventoryConflictError:
                session.rollback()
                return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt_link, vm_ids))
    assert sorted(results) == [False, True]
    with m05_environment.factory() as session:
        links = session.scalars(select(VirtualMachineAsset).where(VirtualMachineAsset.asset_id == asset_id)).all()
        assert len(links) == 1


def test_m05_overview_and_host_resources_share_postgresql_inventory(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-resources-{uuid4()}")
    vm_id = _discover_vm(m05_environment, headers, provider)
    dashboard = m05_environment.client.get("/api/v1/dashboard")
    host = m05_environment.client.get("/api/v1/monitoring/host?page=1&page_size=100")
    assert dashboard.status_code == 200, dashboard.text
    assert host.status_code == 200, host.text
    summary = host.json()
    assert dashboard.json()["vms"]["total"] == summary["inventory"]["discovered_vms"] == summary["total_vms"]
    row = next(item for item in summary["vms"] if item["id"] == vm_id)
    assert row["cpu_cores"] is None and row["ram_mb"] is None and row["disk_gb"] is None
    assert summary["inventory"]["vms_missing_vcpu"] >= 1
    assert summary["inventory"]["vms_missing_ram"] >= 1
    assert summary["inventory"]["vms_missing_disk"] >= 1
    assert summary["captured_at"]
    assert dashboard.json()["alerts"]["source_status"] in {"not_configured", "configured_unverified"}


def test_m05_runtime_role_has_only_required_grants(m05_environment: M05Environment) -> None:
    with m05_environment.runtime_engine.connect() as connection:
        values = connection.execute(
            text(
                "SELECT current_user AS username, "
                "(SELECT rolsuper FROM pg_roles WHERE rolname=current_user) AS is_superuser, "
                "has_schema_privilege(current_user, :schema, 'CREATE') AS schema_create, "
                "has_table_privilege(current_user, :schema || '.assets', 'DELETE') AS assets_delete, "
                "has_column_privilege(current_user, :schema || '.assets', 'registration_source', 'SELECT') AS source_select, "
                "has_column_privilege(current_user, :schema || '.assets', 'registration_source', 'INSERT') AS source_insert, "
                "has_column_privilege(current_user, :schema || '.assets', 'registration_source', 'UPDATE') AS source_update, "
                "has_table_privilege(current_user, :schema || '.vm_jobs', 'DELETE') AS jobs_delete, "
                "has_table_privilege(current_user, :schema || '.audit_logs', 'UPDATE') AS audit_update, "
                "has_table_privilege(current_user, :schema || '.audit_logs', 'DELETE') AS audit_delete, "
                "has_table_privilege(current_user, :schema || '.alembic_version', 'UPDATE') AS version_update, "
                 "has_table_privilege(current_user, :schema || '.asset_groups', 'SELECT') AS groups_select, "
                 "has_table_privilege(current_user, :schema || '.asset_groups', 'INSERT') AS groups_insert, "
                 "has_table_privilege(current_user, :schema || '.asset_tags', 'DELETE') AS tags_delete, "
                 "has_table_privilege(current_user, :schema || '.asset_tag_links', 'INSERT') AS tag_links_insert, "
                 "has_column_privilege(current_user, :schema || '.assets', 'group_id', 'UPDATE') AS group_update, "
                 "has_column_privilege(current_user, :schema || '.assets', 'registration_source', 'UPDATE') AS source_metadata_update, "
                "(SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname=:schema) AS schema_owner"
            ),
            {"schema": m05_environment.schema},
        ).one()
        assert values.is_superuser is False
        assert values.schema_create is False
        assert values.assets_delete is False
        assert values.source_select is True
        assert values.source_insert is True
        assert values.source_update is True
        assert values.jobs_delete is False
        assert values.audit_update is False
        assert values.audit_delete is False
        assert values.version_update is False
        assert values.groups_select is True
        assert values.groups_insert is True
        assert values.tags_delete is True
        assert values.tag_links_insert is True
        assert values.group_update is True
        assert values.source_metadata_update is True
        assert values.schema_owner == MIGRATION_URL.username
        assert values.schema_owner != values.username
        memberships = connection.execute(
            text("SELECT count(*) FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user)")
        ).scalar_one()
        assert memberships == 0

    with m05_environment.factory() as session:
        permission_matrix = {
            role.name: {permission.code for permission in role.permissions}
            for role in session.scalars(select(Role)).all()
        }
        assert {"inventory:manage", "inventory:sync", "jobs:read"} <= permission_matrix["admin"]
        assert "inventory:manage" not in permission_matrix["operator"]
        assert {"inventory:sync", "jobs:read"} <= permission_matrix["operator"]
        assert not {"inventory:manage", "inventory:sync", "jobs:read"} & permission_matrix["viewer"]

    with m05_environment.runtime_engine.connect() as connection:
        for statement in (
            f'CREATE TABLE "{m05_environment.schema}"."runtime_ddl_must_fail" (id integer)',
            f'UPDATE "{m05_environment.schema}".audit_logs SET result = result',
            f'UPDATE "{m05_environment.schema}".alembic_version SET version_num = version_num',
        ):
            with pytest.raises(DBAPIError):
                connection.exec_driver_sql(statement)
            connection.rollback()


def test_m05_asset_group_and_tag_crud_assignment_and_admin_rbac(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    group_name = f"M05 group {uuid4().hex[:8]}"
    tag_name = f"M05 tag {uuid4().hex[:8]}"
    created_group = m05_environment.client.post(
        "/api/v1/inventory/asset-groups", headers=headers, json={"name": group_name, "description": "isolated group"}
    )
    created_tag = m05_environment.client.post("/api/v1/inventory/asset-tags", headers=headers, json={"name": tag_name})
    assert created_group.status_code == 201, created_group.text
    assert created_tag.status_code == 201, created_tag.text
    group_id = created_group.json()["id"]
    tag_id = created_tag.json()["id"]
    assert m05_environment.client.post(
        "/api/v1/inventory/asset-groups", headers=headers, json={"name": group_name}
    ).status_code == 409
    assert m05_environment.client.post(
        "/api/v1/inventory/asset-tags", headers=headers, json={"name": tag_name}
    ).status_code == 409
    assert m05_environment.client.patch(
        f"/api/v1/inventory/asset-groups/{group_id}", headers=headers, json={"name": None}
    ).status_code == 422

    asset_name = f"M05 taxonomy asset {uuid4().hex[:8]}"
    created_asset = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={
            "name": asset_name,
            "hostname": f"m05-taxonomy-{uuid4().hex}.lab",
            "asset_type": "server",
            "group_id": group_id,
            "tag_ids": [tag_id],
        },
    )
    assert created_asset.status_code == 201, created_asset.text
    asset_id = created_asset.json()["id"]
    assert created_asset.json()["group"]["id"] == group_id
    assert [item["id"] for item in created_asset.json()["tags"]] == [tag_id]
    assert m05_environment.client.delete(f"/api/v1/inventory/asset-groups/{group_id}", headers=headers).status_code == 409
    assert m05_environment.client.delete(f"/api/v1/inventory/asset-tags/{tag_id}", headers=headers).status_code == 409

    updated_group = m05_environment.client.patch(
        f"/api/v1/inventory/asset-groups/{group_id}", headers=headers, json={"name": f"{group_name} renamed", "description": None}
    )
    updated_tag = m05_environment.client.patch(
        f"/api/v1/inventory/asset-tags/{tag_id}", headers=headers, json={"name": f"{tag_name} renamed"}
    )
    assert updated_group.status_code == 200, updated_group.text
    assert updated_tag.status_code == 200, updated_tag.text
    updated_asset = m05_environment.client.patch(
        f"/api/v1/inventory/assets/{asset_id}", headers=headers, json={"group_id": None, "tag_ids": []}
    )
    assert updated_asset.status_code == 200, updated_asset.text
    assert updated_asset.json()["group_id"] is None and updated_asset.json()["group"] is None
    assert updated_asset.json()["tags"] == []
    assert m05_environment.client.delete(f"/api/v1/inventory/asset-groups/{group_id}", headers=headers).status_code == 204
    assert m05_environment.client.delete(f"/api/v1/inventory/asset-tags/{tag_id}", headers=headers).status_code == 204
    assert m05_environment.client.get("/api/v1/inventory/asset-groups?limit=1").status_code == 200
    assert m05_environment.client.get("/api/v1/inventory/asset-tags?limit=501").status_code == 422

    user_credentials: list[tuple[str, str]] = []
    with m05_environment.factory.begin() as session:
        roles = {role.name: role for role in session.scalars(select(Role)).all()}
        for suffix, role_name in (("operator", "operator"), ("viewer", "viewer")):
            username = f"m05-taxonomy-{suffix}-{uuid4().hex[:8]}"
            session.add(
                User(
                    username=username,
                    password_hash=hash_password("isolated-test-password"),
                    display_name=f"M05 taxonomy {suffix}",
                    role_id=roles[role_name].id,
                    active=True,
                )
            )
            user_credentials.append((username, role_name))

    assert m05_environment.client.get("/api/v1/inventory/asset-groups").status_code == 200
    for username, role_name in user_credentials:
        with TestClient(m05_environment.application) as role_client:
            role_headers = _login_as(role_client, username, "isolated-test-password")
            assert role_client.get("/api/v1/inventory/asset-tags").status_code == 200
            denied = role_client.post(
                "/api/v1/inventory/asset-groups",
                headers=role_headers,
                json={"name": f"Denied {role_name} {uuid4().hex[:8]}"},
            )
            assert denied.status_code == 403

    with m05_environment.factory() as session:
        assert session.scalar(select(func.count()).select_from(AssetTagLink).where(AssetTagLink.asset_id == asset_id)) == 0
        audit_actions = set(session.scalars(select(AuditLog.action).where(AuditLog.entity_type.in_(("asset_group", "asset_tag")))))
        assert {"assets.group.create", "assets.group.update", "assets.group.delete", "assets.tag.create", "assets.tag.update", "assets.tag.delete"} <= audit_actions


def test_m05_vm_restart_is_graceful_verified_and_available_without_asset_link(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-restart-{uuid4()}", state=VMState.RUNNING)
    vm_id = _discover_vm(m05_environment, headers, provider)
    assert m05_environment.client.get(f"/api/v1/inventory/vms/{vm_id}").json()["asset"] is None

    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "restart"}
    )
    assert queued.status_code == 202, queued.text
    repeated = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "restart"}
    )
    assert repeated.status_code == 202 and repeated.json()["id"] == queued.json()["id"]
    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}, restart_stop_timeout_seconds=0.1, restart_poll_interval_seconds=0.01),
    )
    assert asyncio.run(worker.run_once()) is True
    completed = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert completed["status"] == "succeeded" and completed["attempt_count"] == 1
    assert completed["action"] == "restart" and completed["state_after"] == "running"
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN, LifecycleAction.START]
    with m05_environment.factory() as session:
        audit = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "vm.job.complete", AuditLog.entity_id == str(queued.json()["id"])
            )
        )
        assert audit is not None and audit.result == "succeeded"
        assert audit.details_json == {"vm_id": vm_id, "action": "restart", "error_code": None}


def test_m05_vm_restart_timeout_never_starts_and_stays_uncertain(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-restart-timeout-{uuid4()}", state=VMState.RUNNING)
    provider.ignore_graceful_shutdown = True
    vm_id = _discover_vm(m05_environment, headers, provider)
    queued = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "restart"}
    )
    assert queued.status_code == 202, queued.text
    worker = VMJobWorker(
        m05_environment.factory,
        HypervisorService({ProviderKind.VIRTUALBOX: provider}, restart_stop_timeout_seconds=0.03, restart_poll_interval_seconds=0.01),
    )
    assert asyncio.run(worker.run_once()) is True
    result = m05_environment.client.get(f"/api/v1/jobs/{queued.json()['id']}").json()
    assert result["status"] == "uncertain"
    assert result["error_code"] == "state_verification_pending"
    assert result["attempt_count"] == 1
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]
    assert asyncio.run(worker.run_once()) is False
    assert provider.calls == [LifecycleAction.GRACEFUL_SHUTDOWN]


def test_m05_vm_restart_rejects_stopped_state_and_viewer_actor(m05_environment: M05Environment) -> None:
    headers = _login(m05_environment)
    provider = FakeInventoryProvider(f"m05-restart-invalid-{uuid4()}", state=VMState.STOPPED)
    vm_id = _discover_vm(m05_environment, headers, provider)
    invalid = m05_environment.client.post(
        f"/api/v1/jobs/vms/{vm_id}", headers=headers, json={"action": "restart"}
    )
    assert invalid.status_code == 409
    assert provider.calls == []

    with m05_environment.factory.begin() as session:
        viewer = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer is not None
        username = f"m05-restart-viewer-{uuid4().hex[:8]}"
        session.add(
            User(
                username=username,
                password_hash=hash_password("isolated-test-password"),
                display_name="M05 restart viewer",
                role_id=viewer.id,
                active=True,
            )
        )
    with TestClient(m05_environment.application) as viewer_client:
        viewer_headers = _login_as(viewer_client, username, "isolated-test-password")
        denied = viewer_client.post(
            f"/api/v1/jobs/vms/{vm_id}", headers=viewer_headers, json={"action": "restart"}
        )
        assert denied.status_code == 403
    assert provider.calls == []


def test_m05_upgrade_from_m03_preserves_legacy_rows_and_is_idempotent(m05_environment: M05Environment) -> None:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m05_migration_{uuid4().hex}"
    previous = os.environ.get("MIGRATION_SCHEMA")
    engine = m05_environment.migration_engine
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        os.environ["MIGRATION_SCHEMA"] = schema
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "20261217_02")
        with engine.begin() as connection:
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            connection.execute(
                text(
                    "INSERT INTO legacy_vms (id, name, hypervisor, os, role, state, updated_at) "
                    "VALUES ('legacy-preserve-m05', 'Preserve M03 row', 'legacy', 'test', 'test', 'unknown', '2026-12-17T00:00:00Z')"
                )
            )
        command.upgrade(config, "20261217_03")
        with engine.begin() as connection:
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            connection.execute(
                text(
                    "INSERT INTO assets (name, hostname, hostname_normalized, asset_type) "
                    "VALUES ('Preserve M05 manual asset', 'preserve-m05.lab', 'preserve-m05.lab', 'server')"
                )
            )
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        with engine.connect() as connection:
            connection.exec_driver_sql(f'SET search_path TO "{schema}"')
            row = connection.execute(
                text("SELECT name, state FROM legacy_vms WHERE id='legacy-preserve-m05'")
            ).one()
            asset = connection.execute(
                text("SELECT name, registration_source FROM assets WHERE hostname='preserve-m05.lab'")
            ).one()
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert row == ("Preserve M03 row", "unknown")
        assert asset == ("Preserve M05 manual asset", "manual")
        assert revision == ScriptDirectory.from_config(config).get_current_head()
    finally:
        with engine.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        if previous is None:
            os.environ.pop("MIGRATION_SCHEMA", None)
        else:
            os.environ["MIGRATION_SCHEMA"] = previous


def test_m05_viewer_cannot_manage_assets_or_read_jobs(m05_environment: M05Environment) -> None:
    admin_headers = _login(m05_environment)
    vm_id = _discover_vm(m05_environment, admin_headers, FakeInventoryProvider(f"m05-rbac-{uuid4()}"))
    with m05_environment.factory.begin() as session:
        viewer_role = session.scalar(select(Role).where(Role.name == "viewer"))
        assert viewer_role is not None
        viewer = User(
            username=f"m05-viewer-{uuid4().hex[:8]}",
            password_hash=hash_password("read-only-test-password"),
            display_name="M05 Read Only",
            role_id=viewer_role.id,
            active=True,
        )
        session.add(viewer)
        username = viewer.username
    login_limiter.clear("testclient:ip")
    login_limiter.clear(f"testclient:account:{username}")
    login = m05_environment.client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"username": username, "password": "read-only-test-password"},
    )
    assert login.status_code == 200
    headers = {"Origin": "http://127.0.0.1:5173", "X-CSRF-Token": login.json()["csrf_token"]}
    assert m05_environment.client.get("/api/v1/inventory/vms").status_code == 200
    denied_asset = m05_environment.client.post(
        "/api/v1/inventory/assets",
        headers=headers,
        json={"name": "Forbidden", "hostname": "forbidden.lab", "asset_type": "server"},
    )
    assert denied_asset.status_code == 403
    denied_from_vm = m05_environment.client.post(
        f"/api/v1/inventory/vms/{vm_id}/asset",
        headers=headers,
        json={"asset_type": "server"},
    )
    assert denied_from_vm.status_code == 403
    assert m05_environment.client.get("/api/v1/jobs").status_code == 403
