"""Disposable PostgreSQL dump/restore rehearsal; never connects to cyberlab."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.api.v1.dependencies import get_session
from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url
from app.main import create_app
from app.models.inventory import Asset
from app.services.auth import create_first_admin

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()


def _pg_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL"
    candidates = sorted(program_files.glob(f"*/bin/{name}.exe"), reverse=True)
    if candidates:
        return str(candidates[0])
    pytest.fail(f"Required PostgreSQL client tool {name} was not found; restore rehearsal cannot be verified.")


def _pg_env(password: str) -> dict[str, str]:
    env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP") if key in os.environ}
    env["PGPASSWORD"] = password
    return env


def test_disposable_postgres_dump_restore_preserves_data_and_starts_api() -> None:
    if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
        pytest.fail("TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are required for the isolated restore rehearsal.")
    runtime_url = make_url(TEST_DATABASE_URL)
    migration_url = make_url(TEST_MIGRATION_DATABASE_URL)
    if runtime_url.database != "cyberlab_test" or migration_url.database != "cyberlab_test":
        pytest.fail("The restore rehearsal is restricted to cyberlab_test.")
    if runtime_url.username == migration_url.username:
        pytest.fail("The rehearsal requires separate application and migration roles.")
    if runtime_url.host not in {"127.0.0.1", "::1"} or migration_url.host not in {"127.0.0.1", "::1"}:
        pytest.fail("The restore rehearsal requires loopback-only PostgreSQL connections.")
    if not migration_url.password:
        pytest.fail("The test migration role must be available through the local ignored environment configuration.")

    suffix = uuid4().hex
    source_schema = f"m14_test_{suffix}"
    target_schema = f"m14_restore_{suffix}"
    backend = Path(__file__).resolve().parents[1]
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m14-restore-migration")
    runtime_engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m14-restore-runtime")
    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    try:
        with migration_engine.connect() as connection:
            database, is_superuser, server_addr = connection.execute(
                text(
                    "SELECT current_database(), role.rolsuper, inet_server_addr()::text "
                    "FROM pg_roles role WHERE role.rolname=current_user"
                )
            ).one()
            server_version = connection.scalar(text("SHOW server_version"))
            if database != "cyberlab_test" or is_superuser or (server_addr or "").split("/")[0] not in {"127.0.0.1", "::1"}:
                pytest.fail("The dump/restore rehearsal must use a loopback non-superuser migration role in cyberlab_test.")
            if not isinstance(server_version, str) or not server_version.startswith("18."):
                pytest.fail("The isolated restore rehearsal requires the supported PostgreSQL 18 server.")
        tool_versions = []
        for tool_name in ("pg_dump", "pg_restore", "psql"):
            version = subprocess.run(
                [_pg_tool(tool_name), "--version"], capture_output=True, text=True, timeout=15, check=False
            )
            assert version.returncode == 0
            match = re.search(r"PostgreSQL\)\s+(\d+)", version.stdout)
            assert match is not None
            tool_versions.append(int(match.group(1)))
        assert tool_versions == [18, 18, 18]
        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{source_schema}"')
        os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
        os.environ["MIGRATION_SCHEMA"] = source_schema
        os.environ["CYBERLAB_RUNTIME_ROLE"] = runtime_url.username or ""
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "head")

        @event.listens_for(runtime_engine, "connect")
        def set_source_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{source_schema}"')
                dbapi_connection.commit()
            finally:
                cursor.close()

        runtime_engine.dispose()
        source_factory = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
        login_name = f"restore-admin-{suffix}"
        asset_name = f"restore-fixture-{suffix}"
        with source_factory() as session:
            create_first_admin(session, login_name, "Restore Rehearsal Admin", "Restore-rehearsal-only-password")
            session.add(
                Asset(
                    name=asset_name,
                    hostname=f"{suffix}.restore.invalid",
                    hostname_normalized=f"{suffix}.restore.invalid",
                    asset_type="server",
                    criticality="medium",
                )
            )
            session.commit()

        pg_env = _pg_env(migration_url.password)
        pg_args = [
            "-h", migration_url.host or "127.0.0.1", "-p", str(migration_url.port or 5432),
            "-U", migration_url.username or "", "-d", migration_url.database or "",
        ]
        with tempfile.TemporaryDirectory(prefix="cyberlab-m14-restore-") as temporary:
            temp = Path(temporary)
            archive = temp / "isolated.backup"
            restored_sql = temp / "isolated-restore.sql"
            dump = subprocess.run(
                [_pg_tool("pg_dump"), *pg_args, "--format=custom", f"--schema={source_schema}",
                 "--no-owner", f"--file={archive}"],
                env=pg_env, capture_output=True, text=True, timeout=180, check=False,
            )
            assert dump.returncode == 0, f"pg_dump failed ({dump.returncode}); credentials and connection strings are excluded."
            assert archive.is_file() and archive.stat().st_size > 0
            archive_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            assert len(archive_digest) == 64
            print(f"Disposable test backup SHA-256: {archive_digest}")

            listing = subprocess.run(
                [_pg_tool("pg_restore"), "--list", str(archive)],
                env=pg_env, capture_output=True, text=True, timeout=60, check=False,
            )
            assert listing.returncode == 0 and "assets" in listing.stdout and "alembic_version" in listing.stdout
            render = subprocess.run(
                [_pg_tool("pg_restore"), "--no-owner", f"--file={restored_sql}", str(archive)],
                env=pg_env, capture_output=True, text=True, timeout=60, check=False,
            )
            assert render.returncode == 0 and restored_sql.is_file()
            sql = restored_sql.read_text(encoding="utf-8")
            sql, replacements = re.subn(
                rf"(?<![A-Za-z0-9_]){re.escape(source_schema)}(?![A-Za-z0-9_])",
                target_schema,
                sql,
            )
            assert replacements > 0 and source_schema not in sql
            restored_sql.write_text(sql, encoding="utf-8")
            restore = subprocess.run(
                [_pg_tool("psql"), *pg_args, "-X", "-v", "ON_ERROR_STOP=1", f"--file={restored_sql}"],
                env=pg_env, capture_output=True, text=True, timeout=180, check=False,
            )
            assert restore.returncode == 0, f"Isolated pg_restore replay failed ({restore.returncode}); credentials are excluded."

        with migration_engine.connect() as connection:
            connection.exec_driver_sql(f'SET search_path TO "{target_schema}"')
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            restored_assets = connection.scalar(text("SELECT count(*) FROM assets WHERE name=:name"), {"name": asset_name})
            restored_admins = connection.scalar(text("SELECT count(*) FROM users WHERE username=:name"), {"name": login_name})
            check_constraints = connection.scalar(
                text("SELECT count(*) FROM pg_constraint WHERE connamespace=CAST(:schema AS regnamespace) AND contype='c'"),
                {"schema": target_schema},
            )
        assert revision == "20261219_02"
        assert restored_assets == 1 and restored_admins == 1 and check_constraints > 0

        @event.listens_for(runtime_engine, "connect")
        def set_restored_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{target_schema}"')
                dbapi_connection.commit()
            finally:
                cursor.close()

        runtime_engine.dispose()
        restored_factory: sessionmaker[Session] = sessionmaker(bind=runtime_engine, autoflush=False, expire_on_commit=False)
        application = create_app()

        def override_session():
            with restored_factory() as session:
                yield session

        application.dependency_overrides[get_session] = override_session
        with TestClient(application) as client:
            assert client.get("/api/v1/health").status_code == 200
            login = client.post(
                "/api/v1/auth/login",
                headers={"Origin": "http://127.0.0.1:5173"},
                json={"username": login_name, "password": "Restore-rehearsal-only-password"},
            )
            assert login.status_code == 200
            page = client.get("/api/v1/inventory/assets?page=1&page_size=100")
            assert page.status_code == 200
            assert any(item["name"] == asset_name for item in page.json()["items"])

    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        with migration_engine.begin() as connection:
            for schema in (target_schema, source_schema):
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        runtime_engine.dispose()
        migration_engine.dispose()
