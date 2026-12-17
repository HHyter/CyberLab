"""Grant the runtime role only the privileges used by the application.

Revision ID: 20261217_02
Revises: 20261217_01
Create Date: 2026-12-17
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261217_02"
down_revision = "20261217_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser application role.")

    runtime_record = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname = :role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if runtime_record is None:
        raise RuntimeError("The configured runtime database role does not exist.")
    if any(runtime_record[index] for index in range(1, 6)):
        raise RuntimeError("The runtime database role has elevated PostgreSQL attributes.")
    membership_count = connection.execute(
        sa.text("SELECT count(*) FROM pg_auth_members WHERE member = :role_oid"),
        {"role_oid": runtime_record.oid},
    ).scalar_one()
    if membership_count:
        raise RuntimeError("The runtime database role has inherited or assumable role grants.")

    preparer = connection.dialect.identifier_preparer
    role = preparer.quote(runtime_role)
    migration_role_name = connection.execute(sa.text("SELECT current_user")).scalar_one()
    if migration_role_name == runtime_role:
        raise RuntimeError("The migration owner and application runtime role must be separate.")
    migration_role = preparer.quote(migration_role_name)
    schema_name = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    schema = preparer.quote(schema_name)

    owner_state = connection.execute(
        sa.text(
            "SELECT n.nspowner, current_user::regrole::oid, "
            "(SELECT count(*) FROM pg_class c WHERE c.relnamespace = n.oid "
            "AND c.relkind IN ('r', 'p', 'S', 'v', 'm', 'f') AND c.relowner <> current_user::regrole::oid) "
            "FROM pg_namespace n WHERE n.nspname = :schema"
        ),
        {"schema": schema_name},
    ).one_or_none()
    if owner_state is None or owner_state[0] != owner_state[1]:
        raise RuntimeError("The migration role must own the target schema before runtime grants are applied.")
    if owner_state[2]:
        raise RuntimeError("The migration role must own every relation in the target schema.")
    if owner_state[0] == runtime_record.oid:
        raise RuntimeError("The runtime role cannot own the target schema.")

    # Remove direct and PUBLIC ACLs first. Membership and ownership-derived
    # access were rejected above, so these grants form the entire runtime ACL.
    op.execute(f"REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA {schema} FROM PUBLIC, {role}")
    op.execute(f"REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA {schema} FROM PUBLIC, {role}")
    op.execute(f"REVOKE CREATE ON SCHEMA {schema} FROM PUBLIC, {role}")
    op.execute(f"GRANT USAGE ON SCHEMA {schema} TO {role}")
    if connection.execute(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = :schema AND table_name = 'alembic_version')"
        ),
        {"schema": schema_name},
    ).scalar_one():
        # Alembic updates this row immediately after this revision returns.
        op.execute(f"GRANT SELECT, UPDATE ON TABLE {schema}.{preparer.quote('alembic_version')} TO {migration_role}")

    for table, privileges in {
        "roles": "SELECT",
        "permissions": "SELECT",
        "role_permissions": "SELECT, INSERT, DELETE",
        "users": "SELECT, INSERT, UPDATE",
        "sessions": "SELECT, INSERT, UPDATE, DELETE",
        "audit_logs": "SELECT, INSERT",
        "legacy_vms": "SELECT, UPDATE",
        "legacy_alerts": "SELECT, INSERT, UPDATE",
        "legacy_audit_logs": "SELECT, INSERT",
        "legacy_import_batches": "SELECT, INSERT",
    }.items():
        table_exists = connection.execute(
            sa.text(
                "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = :schema AND table_name = :table AND table_type = 'BASE TABLE')"
            ),
            {"schema": schema_name, "table": table},
        ).scalar_one()
        if table_exists:
            op.execute(f"GRANT {privileges} ON TABLE {schema}.{preparer.quote(table)} TO {role}")

    # Identity sequences are needed for inserts, but callers cannot change a
    # sequence value or use it to read application records.
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA {schema} TO {role}")

    privilege_state = connection.execute(
        sa.text(
            "SELECT has_schema_privilege(:role, :schema, 'USAGE'), "
            "has_schema_privilege(:role, :schema, 'CREATE'), "
            "has_table_privilege(:role, :schema || '.audit_logs', 'SELECT'), "
            "has_table_privilege(:role, :schema || '.audit_logs', 'INSERT'), "
            "has_table_privilege(:role, :schema || '.audit_logs', 'UPDATE'), "
            "has_table_privilege(:role, :schema || '.audit_logs', 'DELETE')"
        ),
        {"role": runtime_role, "schema": schema_name},
    ).one()
    if privilege_state != (True, False, True, True, False, False):
        raise RuntimeError("The effective runtime grants do not match the least-privilege audit policy.")


def downgrade() -> None:
    # Keep runtime access intact when reverting only the Alembic revision.
    # The privilege boundary is a security property and is not broadened here.
    pass
