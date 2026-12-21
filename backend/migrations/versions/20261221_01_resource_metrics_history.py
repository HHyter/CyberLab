"""Add append-only host resource history."""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261221_01"
down_revision = "20261219_02"
branch_labels = None
depends_on = None


def _validate_roles_and_owner() -> tuple[str, str]:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser runtime role.")
    migration_role = connection.execute(sa.text("SELECT current_user")).scalar_one()
    schema = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    runtime = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname=:role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if runtime is None or any(runtime[index] for index in range(1, 6)):
        raise RuntimeError("The runtime role is missing or elevated.")
    if connection.scalar(sa.text("SELECT count(*) FROM pg_auth_members WHERE member=:oid"), {"oid": runtime.oid}):
        raise RuntimeError("The runtime role has inherited or assumable PostgreSQL role grants.")
    owner = connection.execute(
        sa.text("SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname=:schema"), {"schema": schema}
    ).scalar_one_or_none()
    relations_owned = connection.execute(
        sa.text(
            "SELECT NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname=:schema AND c.relkind IN ('r','p','S','v','m','f') "
            "AND c.relowner<>current_user::regrole::oid)"
        ),
        {"schema": schema},
    ).scalar_one()
    if migration_role == runtime_role or owner != migration_role or not relations_owned:
        raise RuntimeError("Migration owner must own the schema and existing relations, separately from runtime.")
    return schema, runtime_role


def _grant_runtime_access() -> None:
    connection = op.get_bind()
    schema_name, runtime_role = _validate_roles_and_owner()
    preparer = connection.dialect.identifier_preparer
    schema = preparer.quote_schema(schema_name)
    role = preparer.quote(runtime_role)
    table = f"{schema}.{preparer.quote('resource_metrics')}"
    op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC, {role}")
    op.execute(f"GRANT SELECT, INSERT ON TABLE {table} TO {role}")
    sequence = connection.execute(
        sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
        {"table_name": f"{schema_name}.resource_metrics"},
    ).scalar_one_or_none()
    if sequence:
        qualified = ".".join(preparer.quote(part) for part in sequence.split("."))
        op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified} FROM PUBLIC, {role}")
        op.execute(f"GRANT USAGE ON SEQUENCE {qualified} TO {role}")
    effective = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role,:table,'SELECT'), "
            "has_table_privilege(:role,:table,'INSERT'), "
            "has_table_privilege(:role,:table,'UPDATE'), "
            "has_table_privilege(:role,:table,'DELETE'), "
            "has_schema_privilege(:role,:schema,'CREATE')"
        ),
        {"role": runtime_role, "table": f"{schema_name}.resource_metrics", "schema": schema_name},
    ).one()
    if effective != (True, True, False, False, False):
        raise RuntimeError("Resource metric runtime grants do not match the append-only least-privilege policy.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.create_table(
        "resource_metrics",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("sampled_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("cpu_pct", sa.Float(), nullable=True),
        sa.Column("ram_pct", sa.Float(), nullable=True),
        sa.Column("disk_pct", sa.Float(), nullable=True),
        sa.Column("disk_path", sa.String(length=260), nullable=True),
        sa.CheckConstraint("cpu_pct IS NULL OR cpu_pct BETWEEN 0 AND 100", name="ck_resource_metrics_cpu_range"),
        sa.CheckConstraint("ram_pct IS NULL OR ram_pct BETWEEN 0 AND 100", name="ck_resource_metrics_ram_range"),
        sa.CheckConstraint("disk_pct IS NULL OR disk_pct BETWEEN 0 AND 100", name="ck_resource_metrics_disk_range"),
    )
    op.create_index("ix_resource_metrics_sampled_at", "resource_metrics", ["sampled_at"])
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Resource metric history is forward-only; use a reviewed corrective revision.")
