"""Allow VM-derived assets to retain unknown guest identity as unknown.

Revision ID: 20261218_01
Revises: 20261217_03
Create Date: 2026-12-18
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261218_01"
down_revision = "20261217_03"
branch_labels = None
depends_on = None


def _verify_runtime_privileges(*, verify_column: bool) -> None:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the application runtime role.")
    schema_name = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    role = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname=:role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if role is None or any(role[index] for index in range(1, 6)):
        raise RuntimeError("The configured runtime role is missing or elevated.")
    if connection.execute(
        sa.text("SELECT count(*) FROM pg_auth_members WHERE member=:oid"), {"oid": role.oid}
    ).scalar_one():
        raise RuntimeError("The runtime role has inherited or assumable PostgreSQL role grants.")
    migration_role = connection.execute(sa.text("SELECT current_user")).scalar_one()
    schema_owner = connection.execute(
        sa.text("SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname=:schema"),
        {"schema": schema_name},
    ).scalar_one_or_none()
    if migration_role == runtime_role or schema_owner != migration_role:
        raise RuntimeError("Migrations must run as the schema owner, separate from the runtime role.")

    column_privileges = (
        ", has_column_privilege(:role, :schema || '.assets', 'registration_source', 'SELECT')"
        ", has_column_privilege(:role, :schema || '.assets', 'registration_source', 'INSERT')"
        ", has_column_privilege(:role, :schema || '.assets', 'registration_source', 'UPDATE')"
        if verify_column
        else ""
    )
    privileges = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role, :schema || '.assets', 'SELECT'), "
            "has_table_privilege(:role, :schema || '.assets', 'INSERT'), "
            "has_table_privilege(:role, :schema || '.assets', 'UPDATE'), "
            "has_table_privilege(:role, :schema || '.assets', 'DELETE'), "
            "has_table_privilege(:role, :schema || '.assets', 'TRUNCATE'), "
            "has_schema_privilege(:role, :schema, 'CREATE')" + column_privileges
        ),
        {"role": runtime_role, "schema": schema_name},
    ).one()
    expected: tuple[bool, ...] = (True, True, True, False, False, False)
    if verify_column:
        expected += (True, True, True)
    if privileges != expected:
        raise RuntimeError("Effective asset runtime privileges do not match the least-privilege policy.")


def upgrade() -> None:
    _verify_runtime_privileges(verify_column=False)
    op.add_column(
        "assets",
        sa.Column("registration_source", sa.String(length=24), server_default="manual", nullable=False),
    )
    op.drop_constraint("ck_assets_asset_network_identity", "assets", type_="check")
    op.create_check_constraint(
        "asset_network_identity_or_vm_source",
        "assets",
        "hostname IS NOT NULL OR ip_address IS NOT NULL OR registration_source = 'virtual_machine'",
    )
    op.create_check_constraint(
        "asset_registration_source",
        "assets",
        "registration_source IN ('manual', 'virtual_machine')",
    )
    _verify_runtime_privileges(verify_column=True)


def downgrade() -> None:
    connection = op.get_bind()
    identity_missing = connection.execute(
        sa.text("SELECT EXISTS (SELECT 1 FROM assets WHERE registration_source='virtual_machine' AND hostname IS NULL AND ip_address IS NULL)")
    ).scalar_one()
    if identity_missing:
        raise RuntimeError("Cannot downgrade while VM-derived assets have no hostname or IP address.")
    op.drop_constraint("asset_registration_source", "assets", type_="check")
    op.drop_constraint("asset_network_identity_or_vm_source", "assets", type_="check")
    op.drop_column("assets", "registration_source")
    op.create_check_constraint(
        "asset_network_identity",
        "assets",
        "hostname IS NOT NULL OR ip_address IS NOT NULL",
    )
