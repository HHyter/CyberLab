"""End-to-end auth/authorization checks against a dedicated PostgreSQL test DB."""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url, get_session
from app.main import create_app
from app.models import AuditLog
from app.services.auth import create_first_admin

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL:
    pytest.skip("TEST_DATABASE_URL is not configured; PostgreSQL integration tests did not run.", allow_module_level=True)

TEST_URL = make_url(TEST_DATABASE_URL)
if TEST_URL.database != "cyberlab_test":
    pytest.fail("TEST_DATABASE_URL must point exactly to the dedicated cyberlab_test database.")


@pytest.fixture(scope="module")
def postgres_client():
    backend = Path(__file__).resolve().parents[1]
    # Keep the raw environment URL for connection; str(URL) masks its password.
    migration_url = TEST_DATABASE_URL
    previous = os.environ.get("MIGRATION_DATABASE_URL")
    previous_schema = os.environ.get("MIGRATION_SCHEMA")
    schema = f"m03_test_{uuid4().hex}"
    os.environ["MIGRATION_DATABASE_URL"] = migration_url
    engine = create_engine_for_url(migration_url, application_name="cyberlab-m03-tests")
    try:
        with engine.connect() as connection:
            current_db, is_superuser = connection.execute(
                text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
            ).one()
            if current_db != TEST_URL.database or is_superuser:
                pytest.fail("PostgreSQL tests require the named non-superuser test database role.")

        with engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        engine.dispose()

        @event.listens_for(engine, "connect")
        def set_isolated_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{schema}"')
            finally:
                cursor.close()

        os.environ["MIGRATION_SCHEMA"] = schema
        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        command.upgrade(config, "head")

        factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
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
            with engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            engine.dispose()
        if previous is None:
            os.environ.pop("MIGRATION_DATABASE_URL", None)
        else:
            os.environ["MIGRATION_DATABASE_URL"] = previous
        if previous_schema is None:
            os.environ.pop("MIGRATION_SCHEMA", None)
        else:
            os.environ["MIGRATION_SCHEMA"] = previous_schema


def test_auth_user_crud_roles_rbac_csrf_and_audit(postgres_client):
    client = postgres_client
    origin = "http://127.0.0.1:5173"
    origin_header = {"Origin": origin}

    response = client.get("/api/v1/users")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"

    response = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "m03admin", "password": "temporary-test-password"},
    )
    assert response.status_code == 200
    admin_csrf = response.json()["csrf_token"]
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.get("/api/v1/users").status_code == 200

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

    response = client.delete(f"/api/v1/users/{user_id}", headers=headers)
    assert response.status_code == 204
    disabled_login = client.post(
        "/api/v1/auth/login",
        headers=origin_header,
        json={"username": "operator1", "password": "long-test-password"},
    )
    assert disabled_login.status_code == 401

    logged = client.get("/api/v1/audit-logs?page=1&page_size=100").json()["items"]
    actions = {entry["action"] for entry in logged}
    assert {"auth.login", "users.create", "users.update", "users.disable", "roles.permissions.update"} <= actions

    response = client.post("/api/v1/auth/logout", headers=origin_header)
    assert response.status_code == 403
    response = client.post("/api/v1/auth/logout", headers=headers)
    assert response.status_code == 204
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
