"""Add Wazuh agents, immutable alert evidence, checkpoints, and quarantine metadata.

Revision ID: 20261218_02
Revises: 20261218_01
Create Date: 2026-12-18
"""

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261218_02"
down_revision = "20261218_01"
branch_labels = None
depends_on = None


def _validate_migration_owner() -> tuple[str, str, str]:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser runtime role.")
    current_role = connection.execute(sa.text("SELECT current_user")).scalar_one()
    schema = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    owner = connection.execute(
        sa.text(
            "SELECT n.nspowner = current_user::regrole::oid AND NOT EXISTS ("
            "SELECT 1 FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind IN ('r','p','S','v','m','f') "
            "AND c.relowner <> current_user::regrole::oid) FROM pg_namespace n WHERE n.nspname=:schema"
        ),
        {"schema": schema},
    ).scalar_one_or_none()
    runtime = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname=:role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if not owner or current_role == runtime_role or runtime is None or any(runtime[index] for index in range(1, 6)):
        raise RuntimeError("Migration owner and least-privilege runtime role are not safely separated.")
    if connection.execute(
        sa.text("SELECT count(*) FROM pg_auth_members WHERE member=:oid"), {"oid": runtime.oid}
    ).scalar_one():
        raise RuntimeError("The runtime role has inherited or assumable PostgreSQL role grants.")
    return schema, current_role, runtime_role


def _grant_runtime_access() -> None:
    connection = op.get_bind()
    schema_name, migration_role, runtime_role = _validate_migration_owner()
    preparer = connection.dialect.identifier_preparer
    schema = preparer.quote_schema(schema_name)
    role = preparer.quote(runtime_role)
    for table in ("security_agents", "security_alerts", "security_source_checkpoints", "security_quarantine"):
        qualified = f"{schema}.{preparer.quote(table)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {qualified} FROM PUBLIC, {role}")
    grants = {
        "security_agents": "SELECT, INSERT",
        "security_alerts": "SELECT, INSERT",
        "security_source_checkpoints": "SELECT, INSERT, UPDATE",
        "security_quarantine": "SELECT, INSERT",
    }
    for table, privileges in grants.items():
        qualified = f"{schema}.{preparer.quote(table)}"
        op.execute(f"GRANT {privileges} ON TABLE {qualified} TO {role}")
    for table, columns in {
        "security_agents": "name, status, asset_id, last_seen_at, observed_at, manager_version, updated_at",
        "security_alerts": "triage_status",
    }.items():
        column_list = ", ".join(preparer.quote(column.strip()) for column in columns.split(","))
        op.execute(f"GRANT UPDATE ({column_list}) ON TABLE {schema}.{preparer.quote(table)} TO {role}")
    for table in ("security_agents", "security_alerts", "security_quarantine"):
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{table}"},
        ).scalar_one_or_none()
        if sequence:
            qualified_sequence = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified_sequence} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified_sequence} TO {role}")

    version_table_exists = connection.execute(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables "
            "WHERE table_schema=:schema AND table_name='alembic_version')"
        ),
        {"schema": schema_name},
    ).scalar_one()
    if version_table_exists:
        op.execute(
            f"GRANT SELECT, UPDATE ON TABLE {schema}.{preparer.quote('alembic_version')} "
            f"TO {preparer.quote(migration_role)}"
        )

    agent_privileges = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role,:table,'SELECT'), has_table_privilege(:role,:table,'INSERT'), "
            "has_table_privilege(:role,:table,'UPDATE'), has_table_privilege(:role,:table,'DELETE'), "
            "has_column_privilege(:role,:table,'name','UPDATE'), "
            "has_column_privilege(:role,:table,'manager_key','UPDATE'), "
            "has_schema_privilege(:role,:schema,'CREATE')"
        ),
        {"role": runtime_role, "table": f"{schema_name}.security_agents", "schema": schema_name},
    ).one()
    alert_privileges = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role,:table,'SELECT'), has_table_privilege(:role,:table,'INSERT'), "
            "has_table_privilege(:role,:table,'UPDATE'), has_table_privilege(:role,:table,'DELETE'), "
            "has_column_privilege(:role,:table,'triage_status','UPDATE'), "
            "has_column_privilege(:role,:table,'raw_json','UPDATE'), "
            "has_column_privilege(:role,:table,'rule_level','UPDATE')"
        ),
        {"role": runtime_role, "table": f"{schema_name}.security_alerts"},
    ).one()
    if agent_privileges != (True, True, False, False, True, False, False):
        raise RuntimeError("Security agent grants do not match the least-privilege policy.")
    if alert_privileges != (True, True, False, False, True, False, False):
        raise RuntimeError("Raw alert evidence must remain immutable to the runtime role.")


def upgrade() -> None:
    _validate_migration_owner()
    op.create_table(
        "security_agents",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("manager_key", sa.String(64), nullable=False),
        sa.Column("external_id", sa.String(64), nullable=False),
        sa.Column("name", sa.String(253), nullable=False),
        sa.Column("status", sa.String(24), server_default="unknown", nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id", ondelete="SET NULL"), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("manager_version", sa.String(40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("manager_key", "external_id", name="uq_security_agents_manager_external"),
        sa.CheckConstraint(
            "status IN ('active','disconnected','pending','never_connected','unknown')",
            name="ck_security_agents_status_supported",
        ),
    )
    op.create_index("ix_security_agents_status", "security_agents", ["status"])
    op.create_index("ix_security_agents_asset", "security_agents", ["asset_id"])

    op.create_table(
        "security_alerts",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("manager_key", sa.String(64), nullable=False),
        sa.Column("external_id", sa.String(180), nullable=False),
        sa.Column("agent_id", sa.Integer(), sa.ForeignKey("security_agents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("agent_external_id", sa.String(64), nullable=True),
        sa.Column("agent_name", sa.String(253), nullable=True),
        sa.Column("rule_id", sa.String(80), nullable=False),
        sa.Column("rule_level", sa.SmallInteger(), nullable=True),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source_ip", postgresql.INET(), nullable=True),
        sa.Column("target_ip", postgresql.INET(), nullable=True),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("raw_json", postgresql.JSONB(), nullable=False),
        sa.Column("raw_sha256", sa.String(64), nullable=False),
        sa.Column("source_generation", sa.String(160), nullable=False),
        sa.Column("source_offset_start", sa.BigInteger(), nullable=False),
        sa.Column("source_offset_end", sa.BigInteger(), nullable=False),
        sa.Column("triage_status", sa.String(24), server_default="open", nullable=False),
        sa.UniqueConstraint("manager_key", "external_id", name="uq_security_alerts_manager_external"),
        sa.CheckConstraint("rule_level IS NULL OR rule_level BETWEEN 0 AND 16", name="ck_security_alerts_rule_level_range"),
        sa.CheckConstraint("severity IN ('low','medium','high','critical','unknown')", name="ck_security_alerts_severity"),
        sa.CheckConstraint("triage_status IN ('open','acknowledged','false_positive')", name="ck_security_alerts_triage_status"),
        sa.CheckConstraint(
            "source_offset_start >= 0 AND source_offset_end >= source_offset_start", name="ck_security_alerts_offsets"
        ),
    )
    op.create_index("ix_security_alerts_event", "security_alerts", ["event_at", "id"])
    op.create_index("ix_security_alerts_triage_event", "security_alerts", ["triage_status", "event_at"])
    op.create_index("ix_security_alerts_agent_event", "security_alerts", ["agent_id", "event_at"])
    op.create_index("ix_security_alerts_severity_event", "security_alerts", ["severity", "event_at"])

    op.create_table(
        "security_source_checkpoints",
        sa.Column("manager_key", sa.String(64), primary_key=True),
        sa.Column("source_generation", sa.String(160), nullable=True),
        sa.Column("byte_offset", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("observed_file_size", sa.BigInteger(), nullable=True),
        sa.Column("source_status", sa.String(24), server_default="unknown", nullable=False),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("gap_detected", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("initial_history_skipped", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("discard_until_newline", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("pending_line_start", sa.BigInteger(), nullable=True),
        sa.Column("pending_line_bytes", sa.Integer(), server_default="0", nullable=False),
        sa.Column("pending_line_digest", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("byte_offset >= 0", name="ck_security_source_checkpoints_offset_nonnegative"),
        sa.CheckConstraint("pending_line_bytes >= 0", name="ck_security_source_checkpoints_pending_bytes_nonnegative"),
        sa.CheckConstraint(
            "source_status IN ('unconfigured','healthy','degraded','stale','gap','unknown')",
            name="ck_security_source_checkpoints_status_supported",
        ),
    )

    op.create_table(
        "security_quarantine",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("manager_key", sa.String(64), nullable=False),
        sa.Column("source_generation", sa.String(160), nullable=False),
        sa.Column("offset_start", sa.BigInteger(), nullable=False),
        sa.Column("offset_end", sa.BigInteger(), nullable=False),
        sa.Column("digest_sha256", sa.String(64), nullable=False),
        sa.Column("reason", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "manager_key", "source_generation", "offset_start", "offset_end", name="uq_security_quarantine_source_range"
        ),
        sa.CheckConstraint("offset_start >= 0 AND offset_end >= offset_start", name="ck_security_quarantine_offsets"),
    )
    op.create_index("ix_security_quarantine_created", "security_quarantine", ["created_at"])
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Security evidence migrations are forward-only; create a reviewed corrective revision instead.")
