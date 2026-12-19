"""Add manual simulation catalog, lifecycle, alert links, and result metadata.

Revision ID: 20261219_02
Revises: 20261219_01
Create Date: 2026-12-19
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261219_02"
down_revision = "20261219_01"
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
        sa.text("SELECT nspowner::regrole::text FROM pg_namespace n WHERE n.nspname=:schema"), {"schema": schema}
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
    grants = {
        "attack_scenarios": ("SELECT, INSERT", ("title", "description", "expected_signal", "enabled", "updated_at")),
        "simulation_sessions": ("SELECT, INSERT", ("status", "started_at", "ended_at", "updated_at")),
        "simulation_alerts": ("SELECT, INSERT", ()),
        "simulation_results": ("SELECT, INSERT", ()),
    }
    for table_name, (table_privileges, update_columns) in grants.items():
        table = f"{schema}.{preparer.quote(table_name)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC, {role}")
        op.execute(f"GRANT {table_privileges} ON TABLE {table} TO {role}")
        if update_columns:
            columns = ", ".join(preparer.quote(column) for column in update_columns)
            op.execute(f"GRANT UPDATE ({columns}) ON TABLE {table} TO {role}")
        if table_name not in {"attack_scenarios", "simulation_sessions"}:
            continue
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{table_name}"},
        ).scalar_one_or_none()
        if sequence:
            qualified = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified} TO {role}")

    checks = []
    for table_name, (table_privileges, update_columns) in grants.items():
        table = f"{schema_name}.{table_name}"
        checks.extend(
            [
                connection.execute(sa.text("SELECT has_table_privilege(:role,:table,'SELECT')"), {"role": runtime_role, "table": table}).scalar_one(),
                connection.execute(sa.text("SELECT has_table_privilege(:role,:table,'INSERT')"), {"role": runtime_role, "table": table}).scalar_one(),
                connection.execute(sa.text("SELECT has_table_privilege(:role,:table,'UPDATE')"), {"role": runtime_role, "table": table}).scalar_one(),
                connection.execute(sa.text("SELECT has_table_privilege(:role,:table,'DELETE')"), {"role": runtime_role, "table": table}).scalar_one(),
            ]
        )
        checks.extend(
            connection.execute(
                sa.text("SELECT has_column_privilege(:role,:table,:column,'UPDATE')"),
                {"role": runtime_role, "table": table, "column": column},
            ).scalar_one()
            for column in update_columns
        )
    checks.append(
        connection.execute(sa.text("SELECT has_schema_privilege(:role,:schema,'CREATE')"), {"role": runtime_role, "schema": schema_name}).scalar_one()
    )
    expected: list[bool] = []
    for _, (_, update_columns) in grants.items():
        expected.extend([True, True, False, False])
        expected.extend([True] * len(update_columns))
    expected.append(False)
    if checks != expected:
        raise RuntimeError("Simulation runtime grants do not match the least-privilege policy.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.create_table(
        "attack_scenarios",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.String(2000), nullable=False),
        sa.Column("expected_signal", sa.String(240), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("code", name="uq_attack_scenarios_code"),
        sa.CheckConstraint("length(code) BETWEEN 1 AND 80", name="ck_attack_scenarios_code_length"),
        sa.CheckConstraint("length(title) BETWEEN 1 AND 160", name="ck_attack_scenarios_title_length"),
        sa.CheckConstraint("length(expected_signal) BETWEEN 1 AND 240", name="ck_attack_scenarios_expected_signal_length"),
    )
    op.create_index("ix_attack_scenarios_enabled", "attack_scenarios", ["enabled"])
    op.create_table(
        "simulation_sessions",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("scenario_id", sa.Integer(), sa.ForeignKey("attack_scenarios.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("source_vm_id", sa.Integer(), sa.ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("target_vm_id", sa.Integer(), sa.ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(16), server_default="planned", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('planned','running','completed','cancelled')", name="ck_simulation_sessions_status"),
        sa.CheckConstraint("source_vm_id <> target_vm_id", name="ck_simulation_sessions_distinct_vms"),
        sa.CheckConstraint("ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at", name="ck_simulation_sessions_time_order"),
        sa.CheckConstraint("status <> 'completed' OR (started_at IS NOT NULL AND ended_at IS NOT NULL)", name="ck_simulation_sessions_completed_times"),
        sa.CheckConstraint("status <> 'running' OR (started_at IS NOT NULL AND ended_at IS NULL)", name="ck_simulation_sessions_running_times"),
    )
    op.create_index("ix_simulation_sessions_user_created", "simulation_sessions", ["user_id", "created_at", "id"])
    op.create_index("ix_simulation_sessions_target_status", "simulation_sessions", ["target_vm_id", "status"])
    op.create_index(
        "uq_simulation_sessions_running_target", "simulation_sessions", ["target_vm_id"], unique=True,
        postgresql_where=sa.text("status = 'running'"),
    )
    op.create_table(
        "simulation_alerts",
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("simulation_sessions.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("alert_id", sa.BigInteger(), sa.ForeignKey("security_alerts.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("match_method", sa.String(24), nullable=False),
        sa.Column("match_reason", sa.String(1000), nullable=False),
        sa.Column("linked_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("match_method IN ('manual','confirmed_source')", name="ck_simulation_alerts_match_method"),
        sa.CheckConstraint("length(match_reason) BETWEEN 1 AND 1000", name="ck_simulation_alerts_reason_length"),
    )
    op.create_index("ix_simulation_alerts_alert", "simulation_alerts", ["alert_id"])
    op.create_table(
        "simulation_results",
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("simulation_sessions.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("detected", sa.Boolean(), nullable=True),
        sa.Column("detection_latency_ms", sa.Integer(), nullable=True),
        sa.Column("notification_latency_ms", sa.Integer(), nullable=True),
        sa.Column("evidence_source", sa.String(24), server_default="unknown", nullable=False),
        sa.Column("notes", sa.String(2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("detection_latency_ms IS NULL OR detection_latency_ms >= 0", name="ck_simulation_results_detection_latency"),
        sa.CheckConstraint("notification_latency_ms IS NULL OR notification_latency_ms >= 0", name="ck_simulation_results_notification_latency"),
        sa.CheckConstraint("evidence_source IN ('manual','correlated_alert','unknown')", name="ck_simulation_results_evidence_source"),
        sa.CheckConstraint("notes IS NULL OR length(notes) <= 2000", name="ck_simulation_results_notes_length"),
    )
    scenario_table = sa.table(
        "attack_scenarios",
        sa.column("code", sa.String()),
        sa.column("title", sa.String()),
        sa.column("description", sa.String()),
        sa.column("expected_signal", sa.String()),
        sa.column("enabled", sa.Boolean()),
    )
    op.bulk_insert(
        scenario_table,
        [
            {
                "code": "manual-evidence-review",
                "title": "Manual evidence review",
                "description": "Record an owner-authorized lab activity and review existing evidence. CyberLab does not execute commands or change guest state.",
                "expected_signal": "A verified alert or explicitly unknown",
                "enabled": True,
            }
        ],
    )
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Simulation evidence is forward-only; use a reviewed corrective revision.")
