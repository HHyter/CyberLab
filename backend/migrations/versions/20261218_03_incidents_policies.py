"""Add incident workflow, policies, append-only history, and notification intents.

Revision ID: 20261218_03
Revises: 20261218_02
Create Date: 2026-12-18
"""

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261218_03"
down_revision = "20261218_02"
branch_labels = None
depends_on = None


def _validate_roles_and_owner() -> tuple[str, str, str]:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser runtime role.")
    migration_role = connection.execute(sa.text("SELECT current_user")).scalar_one()
    schema = connection.execute(sa.text("SELECT current_schema()")).scalar_one()
    schema_owner = connection.execute(
        sa.text("SELECT nspowner::regrole::text FROM pg_namespace n WHERE n.nspname=:schema"),
        {"schema": schema},
    ).scalar_one_or_none()
    runtime = connection.execute(
        sa.text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname=:role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if runtime is None or any(runtime[index] for index in range(1, 6)):
        raise RuntimeError("The runtime role is missing or elevated.")
    if connection.execute(
        sa.text("SELECT count(*) FROM pg_auth_members WHERE member=:oid"), {"oid": runtime.oid}
    ).scalar_one():
        raise RuntimeError("The runtime role has inherited or assumable PostgreSQL role grants.")
    all_owned = connection.execute(
        sa.text(
            "SELECT n.nspowner=current_user::regrole::oid AND NOT EXISTS ("
            "SELECT 1 FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind IN ('r','p','S','v','m','f') "
            "AND c.relowner<>current_user::regrole::oid) FROM pg_namespace n WHERE n.nspname=:schema"
        ),
        {"schema": schema},
    ).scalar_one_or_none()
    if migration_role == runtime_role or schema_owner != migration_role or not all_owned:
        raise RuntimeError("Migration owner must own the schema and every relation, separately from runtime.")
    return schema, migration_role, runtime_role


def _grant_runtime_access() -> None:
    connection = op.get_bind()
    schema_name, migration_role, runtime_role = _validate_roles_and_owner()
    preparer = connection.dialect.identifier_preparer
    schema = preparer.quote_schema(schema_name)
    role = preparer.quote(runtime_role)
    tables = {
        "security_policies": "SELECT, INSERT",
        "incidents": "SELECT, INSERT, UPDATE",
        "incident_alerts": "SELECT, INSERT",
        "incident_comments": "SELECT, INSERT",
        "incident_history": "SELECT, INSERT",
        "notifications": "SELECT, INSERT",
    }
    for table, privileges in tables.items():
        qualified = f"{schema}.{preparer.quote(table)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {qualified} FROM PUBLIC, {role}")
        op.execute(f"GRANT {privileges} ON TABLE {qualified} TO {role}")
    policy_columns = "description, min_rule_level, enabled, auto_incident, updated_by, updated_at"
    op.execute(
        f"GRANT UPDATE ({', '.join(preparer.quote(name.strip()) for name in policy_columns.split(','))}) "
        f"ON TABLE {schema}.{preparer.quote('security_policies')} TO {role}"
    )
    op.execute(
        f"GRANT UPDATE ({preparer.quote('read_at')}) ON TABLE {schema}.{preparer.quote('notifications')} TO {role}"
    )
    for table in ("security_policies", "incidents", "incident_comments", "incident_history", "notifications"):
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
        op.execute(
            f"GRANT SELECT, UPDATE ON TABLE {schema}.{preparer.quote('alembic_version')} "
            f"TO {preparer.quote(migration_role)}"
        )
    effective = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role,:table,'SELECT'), has_table_privilege(:role,:table,'INSERT'), "
            "has_table_privilege(:role,:table,'UPDATE'), has_table_privilege(:role,:table,'DELETE'), "
            "has_column_privilege(:role,:table,'title','UPDATE'), "
            "has_table_privilege(:role,:policy,'DELETE'), "
            "has_column_privilege(:role,:policy,'name','UPDATE'), "
            "has_column_privilege(:role,:policy,'enabled','UPDATE'), "
            "has_table_privilege(:role,:history,'UPDATE'), has_table_privilege(:role,:history,'DELETE'), "
            "has_table_privilege(:role,:comments,'UPDATE'), has_table_privilege(:role,:comments,'DELETE'), "
            "has_column_privilege(:role,:notifications,'read_at','UPDATE'), "
            "has_column_privilege(:role,:notifications,'payload_json','UPDATE'), "
            "has_schema_privilege(:role,:schema,'CREATE')"
        ),
        {
            "role": runtime_role,
            "table": f"{schema_name}.incidents",
            "policy": f"{schema_name}.security_policies",
            "history": f"{schema_name}.incident_history",
            "comments": f"{schema_name}.incident_comments",
            "notifications": f"{schema_name}.notifications",
            "schema": schema_name,
        },
    ).one()
    expected = (True, True, True, False, True, False, False, True, False, False, False, False, True, False, False)
    if effective != expected:
        raise RuntimeError("Incident/policy runtime grants do not match the least-privilege policy.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.create_table(
        "security_policies",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("min_rule_level", sa.SmallInteger(), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("auto_incident", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_security_policies_name"),
        sa.CheckConstraint("min_rule_level BETWEEN 0 AND 15", name="ck_security_policies_min_rule_level"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 120", name="ck_security_policies_name_length"),
    )
    op.create_index("ix_security_policies_enabled", "security_policies", ["enabled"])
    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(16), server_default="unknown", nullable=False),
        sa.Column("status", sa.String(24), server_default="open", nullable=False),
        sa.Column("assignee_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("auto_alert_id", sa.BigInteger(), sa.ForeignKey("security_alerts.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("trigger_policy_id", sa.Integer(), sa.ForeignKey("security_policies.id", ondelete="SET NULL"), nullable=True),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("auto_alert_id", name="uq_incidents_auto_alert"),
        sa.CheckConstraint("status IN ('open','investigating','resolved','closed')", name="ck_incidents_status_supported"),
        sa.CheckConstraint("priority IN ('low','medium','high','critical','unknown')", name="ck_incidents_priority_supported"),
        sa.CheckConstraint("version >= 1", name="ck_incidents_version_positive"),
    )
    op.create_index("ix_incidents_status_updated", "incidents", ["status", "updated_at"])
    op.create_index("ix_incidents_assignee_status", "incidents", ["assignee_id", "status"])
    op.create_table(
        "incident_alerts",
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("alert_id", sa.BigInteger(), sa.ForeignKey("security_alerts.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("linked_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("linked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "incident_comments",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("length(body) BETWEEN 1 AND 4000", name="ck_incident_comments_body_length"),
    )
    op.create_index("ix_incident_comments_incident_created", "incident_comments", ["incident_id", "created_at"])
    op.create_table(
        "incident_history",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("from_status", sa.String(24), nullable=True),
        sa.Column("to_status", sa.String(24), nullable=True),
        sa.Column("reason", sa.String(2000), nullable=True),
        sa.Column("details_json", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_incident_history_incident_created", "incident_history", ["incident_id", "created_at", "id"])
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("alert_id", sa.BigInteger(), sa.ForeignKey("security_alerts.id", ondelete="SET NULL"), nullable=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("payload_json", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "incident_id", "kind", name="uq_notifications_user_incident_kind"),
        sa.CheckConstraint("incident_id IS NOT NULL OR alert_id IS NOT NULL", name="ck_notifications_has_target"),
    )
    op.create_index("ix_notifications_user_created", "notifications", ["user_id", "created_at"])
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Incident history and notification intents are forward-only; use a reviewed corrective revision.")
