"""Add managed inventory, assets, VM links and durable lifecycle jobs.

Revision ID: 20261217_03
Revises: 20261217_02
Create Date: 2026-12-17
"""

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261217_03"
down_revision = "20261217_02"
branch_labels = None
depends_on = None

NEW_PERMISSIONS = ("inventory:manage", "inventory:sync", "jobs:read")


def upgrade() -> None:
    op.create_table(
        "hypervisors",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("executable_path", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("available", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("version", sa.String(80), nullable=True),
        sa.Column("capabilities_json", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_code", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_hypervisors_name"),
        sa.UniqueConstraint("kind", name="uq_hypervisors_kind"),
        sa.CheckConstraint("kind IN ('vmware', 'virtualbox')", name="ck_hypervisors_hypervisor_kind_supported"),
    )
    op.create_table(
        "assets",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("hostname", sa.String(253), nullable=True),
        sa.Column("hostname_normalized", sa.String(253), nullable=True),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("asset_type", sa.String(32), nullable=False),
        sa.Column("criticality", sa.String(16), server_default="unknown", nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("hostname_normalized", name="uq_assets_hostname_normalized"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 160", name="ck_assets_asset_name_length"),
        sa.CheckConstraint(
            "asset_type IN ('server', 'workstation', 'network_device', 'security_appliance', 'other')",
            name="ck_assets_asset_type_supported",
        ),
        sa.CheckConstraint(
            "criticality IN ('unknown', 'low', 'medium', 'high', 'critical')",
            name="ck_assets_asset_criticality",
        ),
        sa.CheckConstraint("hostname IS NOT NULL OR ip_address IS NOT NULL", name="ck_assets_asset_network_identity"),
    )
    op.create_index(
        "uq_assets_ip_address",
        "assets",
        ["ip_address"],
        unique=True,
        postgresql_where=sa.text("ip_address IS NOT NULL"),
    )
    op.create_index("ix_assets_type_archived", "assets", ["asset_type", "archived_at"])
    op.create_index("ix_assets_owner_id", "assets", ["owner_id"])

    op.create_table(
        "virtual_machines",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("hypervisor_id", sa.Integer(), sa.ForeignKey("hypervisors.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("identifier", sa.String(128), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column("observed_status", sa.String(24), server_default="unknown", nullable=False),
        sa.Column("raw_state", sa.String(120), nullable=True),
        sa.Column("capabilities_json", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stale", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("os_type", sa.String(80), nullable=True),
        sa.Column("criticality", sa.String(16), server_default="unknown", nullable=False),
        sa.Column("cpu_cores", sa.Integer(), nullable=True),
        sa.Column("ram_mb", sa.Integer(), nullable=True),
        sa.Column("disk_gb", sa.Integer(), nullable=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("hypervisor_id", "identifier", name="uq_virtual_machines_provider_identity"),
        sa.CheckConstraint(
            "observed_status IN ('running', 'stopped', 'paused', 'suspended', 'transitioning', 'unknown', 'unavailable')",
            name="ck_virtual_machines_vm_observed_status_supported",
        ),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 200", name="ck_virtual_machines_vm_name_length"),
        sa.CheckConstraint("criticality IN ('unknown', 'low', 'medium', 'high', 'critical')", name="ck_virtual_machines_vm_criticality"),
        sa.CheckConstraint("cpu_cores IS NULL OR cpu_cores BETWEEN 1 AND 512", name="ck_virtual_machines_vm_cpu_cores_range"),
        sa.CheckConstraint("ram_mb IS NULL OR ram_mb BETWEEN 1 AND 4194304", name="ck_virtual_machines_vm_ram_mb_range"),
        sa.CheckConstraint("disk_gb IS NULL OR disk_gb BETWEEN 1 AND 1048576", name="ck_virtual_machines_vm_disk_gb_range"),
    )
    op.create_index("ix_virtual_machines_provider_state", "virtual_machines", ["hypervisor_id", "observed_status"])
    op.create_index("ix_virtual_machines_last_seen", "virtual_machines", ["last_seen_at"])
    op.create_index("ix_virtual_machines_archived", "virtual_machines", ["archived_at"])
    op.create_index("ix_virtual_machines_owner", "virtual_machines", ["owner_id"])

    op.create_table(
        "vm_assets",
        sa.Column("vm_id", sa.Integer(), sa.ForeignKey("virtual_machines.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("linked_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("linked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("asset_id", name="uq_vm_assets_asset_id"),
    )
    op.create_table(
        "inventory_sync_runs",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("complete", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("observed_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("request_id", sa.String(64), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("provider IN ('vmware', 'virtualbox')", name="ck_inventory_sync_runs_sync_provider_supported"),
        sa.CheckConstraint("status IN ('running', 'succeeded', 'partial', 'failed')", name="ck_inventory_sync_runs_sync_status_supported"),
        sa.CheckConstraint("observed_count >= 0", name="ck_inventory_sync_runs_sync_observed_count_nonnegative"),
    )
    op.create_index("ix_inventory_sync_runs_provider_started", "inventory_sync_runs", ["provider", "started_at"])

    op.create_table(
        "vm_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("vm_id", sa.Integer(), sa.ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(24), nullable=False),
        sa.Column("status", sa.String(24), server_default="queued", nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("request_id", sa.String(64), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=True),
        sa.Column("state_before", sa.String(24), nullable=True),
        sa.Column("state_after", sa.String(24), nullable=True),
        sa.Column("result_json", postgresql.JSONB(), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("claim_token", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("action IN ('start', 'graceful_shutdown', 'suspend', 'resume')", name="ck_vm_jobs_vm_job_action_supported"),
        sa.CheckConstraint("status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled', 'uncertain')", name="ck_vm_jobs_vm_job_status_supported"),
        sa.CheckConstraint("attempt_count BETWEEN 0 AND 1", name="ck_vm_jobs_vm_job_attempt_count_once"),
    )
    op.create_index("ix_vm_jobs_status_created", "vm_jobs", ["status", "created_at"])
    op.create_index(
        "uq_vm_jobs_active_target",
        "vm_jobs",
        ["vm_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running', 'uncertain')"),
    )
    op.create_index(
        "uq_vm_jobs_idempotency_key",
        "vm_jobs",
        ["idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    bind = op.get_bind()
    schema_name = bind.execute(sa.text("SELECT current_schema()")).scalar_one()
    # Revision 20261217_01 seeds permission IDs explicitly. Reset its identity
    # sequence before inserting new permission rows so a fresh upgrade cannot
    # reuse one of those existing IDs.
    bind.execute(
        sa.text(
            "SELECT setval(pg_get_serial_sequence(:qualified_table, 'id')::regclass, "
            "GREATEST(COALESCE((SELECT MAX(id) FROM permissions), 1), 1), true)"
        ),
        {"qualified_table": f'{schema_name}.permissions'},
    )
    bind.execute(
        sa.text("INSERT INTO permissions (code) VALUES (:code) ON CONFLICT (code) DO NOTHING"),
        [{"code": code} for code in NEW_PERMISSIONS],
    )
    # Keep asset administration restricted to admin. Operators receive only
    # refresh/read rights needed to follow their existing VM operations.
    for role_name, permission_codes in {
        "admin": NEW_PERMISSIONS,
        "operator": ("inventory:sync", "jobs:read"),
    }.items():
        bind.execute(
            sa.text(
                "INSERT INTO role_permissions (role_id, permission_id) "
                "SELECT role.id, permission.id FROM roles role CROSS JOIN permissions permission "
                "WHERE role.name = :role_name AND permission.code IN :codes ON CONFLICT DO NOTHING"
            ).bindparams(sa.bindparam("codes", expanding=True)),
            {"role_name": role_name, "codes": list(permission_codes)},
        )
    _grant_runtime_access()


def _grant_runtime_access() -> None:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser application role.")
    role_state = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname = :name"
        ),
        {"name": runtime_role},
    ).one_or_none()
    if role_state is None or any(role_state[index] for index in range(1, 6)):
        raise RuntimeError("The configured runtime role is missing or has elevated PostgreSQL attributes.")
    if connection.execute(
        sa.text("SELECT count(*) FROM pg_auth_members WHERE member = :oid"), {"oid": role_state.oid}
    ).scalar_one():
        raise RuntimeError("The runtime database role has inherited or assumable role grants.")
    migration_user = connection.execute(sa.text("SELECT current_user")).scalar_one()
    if migration_user == runtime_role:
        raise RuntimeError("The migration owner and application runtime role must be separate.")
    schema_name = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    preparer = connection.dialect.identifier_preparer
    schema = preparer.quote_schema(schema_name)
    role = preparer.quote(runtime_role)
    owner = connection.execute(
        sa.text(
            "SELECT n.nspowner = current_user::regrole::oid AND NOT EXISTS ("
            "SELECT 1 FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind IN ('r','p','S','v','m','f') "
            "AND c.relowner <> current_user::regrole::oid) FROM pg_namespace n WHERE n.nspname=:schema"
        ),
        {"schema": schema_name},
    ).scalar_one_or_none()
    if not owner or role_state.oid == connection.execute(
        sa.text("SELECT nspowner FROM pg_namespace WHERE nspname=:schema"), {"schema": schema_name}
    ).scalar_one():
        raise RuntimeError("The migration owner must own the schema and every relation; runtime must not own them.")

    table_grants = {
        "hypervisors": "SELECT, INSERT, UPDATE",
        "assets": "SELECT, INSERT, UPDATE",
        "virtual_machines": "SELECT, INSERT, UPDATE",
        "vm_assets": "SELECT, INSERT, DELETE",
        "inventory_sync_runs": "SELECT, INSERT, UPDATE",
        "vm_jobs": "SELECT, INSERT, UPDATE",
    }
    for table, privileges in table_grants.items():
        qualified = f"{schema}.{preparer.quote(table)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {qualified} FROM PUBLIC, {role}")
        op.execute(f"GRANT {privileges} ON TABLE {qualified} TO {role}")
    for table in ("hypervisors", "assets", "virtual_machines", "inventory_sync_runs"):
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{table}"},
        ).scalar_one_or_none()
        if sequence:
            qualified_sequence = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified_sequence} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified_sequence} TO {role}")

    version_exists = connection.execute(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
            "WHERE table_schema=:schema AND table_name='alembic_version')"
        ),
        {"schema": schema_name},
    ).scalar_one()
    if version_exists:
        op.execute(f"GRANT SELECT, UPDATE ON TABLE {schema}.{preparer.quote('alembic_version')} TO {preparer.quote(migration_user)}")

    effective = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role, :schema || '.assets', 'SELECT'), "
            "has_table_privilege(:role, :schema || '.assets', 'INSERT'), "
            "has_table_privilege(:role, :schema || '.assets', 'UPDATE'), "
            "has_table_privilege(:role, :schema || '.assets', 'DELETE'), "
            "has_table_privilege(:role, :schema || '.vm_jobs', 'SELECT'), "
            "has_table_privilege(:role, :schema || '.vm_jobs', 'INSERT'), "
            "has_table_privilege(:role, :schema || '.vm_jobs', 'UPDATE'), "
            "has_table_privilege(:role, :schema || '.vm_jobs', 'DELETE'), "
            "has_schema_privilege(:role, :schema, 'CREATE')"
        ),
        {"role": runtime_role, "schema": schema_name},
    ).one()
    if effective != (True, True, True, False, True, True, True, False, False):
        raise RuntimeError("The effective inventory/job runtime grants violate least privilege.")


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM role_permissions WHERE permission_id IN "
            "(SELECT id FROM permissions WHERE code IN :codes)"
        ).bindparams(sa.bindparam("codes", expanding=True)),
        {"codes": list(NEW_PERMISSIONS)},
    )
    bind.execute(
        sa.text("DELETE FROM permissions WHERE code IN :codes").bindparams(
            sa.bindparam("codes", expanding=True)
        ),
        {"codes": list(NEW_PERMISSIONS)},
    )
    op.drop_index("uq_vm_jobs_idempotency_key", table_name="vm_jobs")
    op.drop_index("uq_vm_jobs_active_target", table_name="vm_jobs")
    op.drop_index("ix_vm_jobs_status_created", table_name="vm_jobs")
    op.drop_table("vm_jobs")
    op.drop_index("ix_inventory_sync_runs_provider_started", table_name="inventory_sync_runs")
    op.drop_table("inventory_sync_runs")
    op.drop_table("vm_assets")
    op.drop_index("ix_virtual_machines_owner", table_name="virtual_machines")
    op.drop_index("ix_virtual_machines_archived", table_name="virtual_machines")
    op.drop_index("ix_virtual_machines_last_seen", table_name="virtual_machines")
    op.drop_index("ix_virtual_machines_provider_state", table_name="virtual_machines")
    op.drop_table("virtual_machines")
    op.drop_index("ix_assets_owner_id", table_name="assets")
    op.drop_index("ix_assets_type_archived", table_name="assets")
    op.drop_index("uq_assets_ip_address", table_name="assets")
    op.drop_table("assets")
    op.drop_table("hypervisors")
