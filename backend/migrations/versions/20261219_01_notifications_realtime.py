"""Add idempotent notification identity, per-user preferences, and grants.

Revision ID: 20261219_01
Revises: 20261218_03
Create Date: 2026-12-19
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261219_01"
down_revision = "20261218_03"
branch_labels = None
depends_on = None


def _validate_roles_and_owner() -> tuple[str, str]:
    connection = op.get_bind()
    runtime_role = os.environ.get("CYBERLAB_RUNTIME_ROLE", "").strip()
    if not runtime_role:
        raise RuntimeError("CYBERLAB_RUNTIME_ROLE must identify the non-superuser runtime role.")
    migration_role = connection.execute(sa.text("SELECT current_user")).scalar_one()
    schema = connection.execute(sa.text("SELECT current_schema()" )).scalar_one()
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
    schema_owner = connection.execute(
        sa.text("SELECT nspowner::regrole::text FROM pg_namespace n WHERE n.nspname=:schema"),
        {"schema": schema},
    ).scalar_one_or_none()
    all_owned = connection.execute(
        sa.text(
            "SELECT n.nspowner=current_user::regrole::oid AND NOT EXISTS ("
            "SELECT 1 FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind IN ('r','p','S','v','m','f') "
            "AND c.relowner<>current_user::regrole::oid) FROM pg_namespace n WHERE n.nspname=:schema"
        ),
        {"schema": schema},
    ).scalar_one_or_none()
    if migration_role == runtime_role or schema_owner != migration_role or not all_owned:
        raise RuntimeError("Migration owner must own the schema and all relations, separately from runtime.")
    return schema, runtime_role


def _grant_runtime_access() -> None:
    connection = op.get_bind()
    schema_name, runtime_role = _validate_roles_and_owner()
    preparer = connection.dialect.identifier_preparer
    schema = preparer.quote_schema(schema_name)
    role = preparer.quote(runtime_role)
    notification_table = f"{schema}.{preparer.quote('notifications')}"
    preferences_table = f"{schema}.{preparer.quote('notification_preferences')}"

    op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {notification_table} FROM PUBLIC, {role}")
    op.execute(f"GRANT SELECT, INSERT ON TABLE {notification_table} TO {role}")
    op.execute(f"GRANT UPDATE ({preparer.quote('read_at')}) ON TABLE {notification_table} TO {role}")
    op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {preferences_table} FROM PUBLIC, {role}")
    op.execute(f"GRANT SELECT, INSERT ON TABLE {preferences_table} TO {role}")
    op.execute(
        f"GRANT UPDATE ({preparer.quote('min_severity')}, {preparer.quote('sound_enabled')}, "
        f"{preparer.quote('updated_at')}) ON TABLE {preferences_table} TO {role}"
    )
    for table_name in ("notifications",):
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{table_name}"},
        ).scalar_one_or_none()
        if sequence:
            qualified_sequence = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified_sequence} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified_sequence} TO {role}")

    effective = connection.execute(
        sa.text(
            "SELECT has_table_privilege(:role,:notifications,'SELECT'), "
            "has_table_privilege(:role,:notifications,'INSERT'), "
            "has_table_privilege(:role,:notifications,'UPDATE'), "
            "has_table_privilege(:role,:notifications,'DELETE'), "
            "has_column_privilege(:role,:notifications,'read_at','UPDATE'), "
            "has_column_privilege(:role,:notifications,'event_key','UPDATE'), "
            "has_table_privilege(:role,:preferences,'SELECT'), "
            "has_table_privilege(:role,:preferences,'INSERT'), "
            "has_table_privilege(:role,:preferences,'UPDATE'), "
            "has_table_privilege(:role,:preferences,'DELETE'), "
            "has_column_privilege(:role,:preferences,'min_severity','UPDATE'), "
            "has_column_privilege(:role,:preferences,'created_at','UPDATE'), "
            "has_schema_privilege(:role,:schema,'CREATE')"
        ),
        {
            "role": runtime_role,
            "notifications": f"{schema_name}.notifications",
            "preferences": f"{schema_name}.notification_preferences",
            "schema": schema_name,
        },
    ).one()
    if effective != (True, True, False, False, True, False, True, True, False, False, True, False, False):
        raise RuntimeError("Notification runtime grants do not match the least-privilege policy.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.add_column("notifications", sa.Column("event_key", sa.String(length=160), nullable=True))
    op.execute(
        "UPDATE notifications SET event_key = CASE "
        "WHEN incident_id IS NOT NULL THEN 'incident:' || incident_id::text || ':' || kind "
        "ELSE 'alert:' || alert_id::text || ':' || kind END"
    )
    duplicate = op.get_bind().execute(
        sa.text(
            "SELECT 1 FROM notifications GROUP BY user_id,event_key HAVING count(*) > 1 LIMIT 1"
        )
    ).first()
    if duplicate:
        raise RuntimeError("Existing notification rows collide on deterministic event identity; no rows were removed.")
    op.alter_column("notifications", "event_key", existing_type=sa.String(length=160), nullable=False)
    op.create_unique_constraint("uq_notifications_user_event_key", "notifications", ["user_id", "event_key"])
    op.create_index("ix_notifications_user_unread_created", "notifications", ["user_id", "read_at", "created_at", "id"])
    op.create_table(
        "notification_preferences",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("min_severity", sa.String(length=16), server_default="low", nullable=False),
        sa.Column("sound_enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "min_severity IN ('low','medium','high','critical')",
            name="ck_notification_preferences_min_severity",
        ),
    )
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Notification history and preference changes are forward-only; use a reviewed corrective revision.")
