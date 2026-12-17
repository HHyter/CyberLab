"""Create identity, audit and legacy compatibility tables.

Revision ID: 20261217_01
Revises:
Create Date: 2026-12-17
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261217_01"
down_revision = None
branch_labels = None
depends_on = None


PERMISSIONS = [
    "inventory:read",
    "security:summary:read",
    "security:raw:read",
    "vm:operate",
    "assets:manage",
    "agents:manage",
    "alerts:triage",
    "incidents:manage",
    "simulations:manage",
    "policies:manage",
    "users:manage",
    "roles:read",
    "roles:manage",
    "audit:read",
    "reports:export",
    "notifications:own",
    "session:own",
]

ROLE_PERMISSIONS = {
    "admin": PERMISSIONS,
    "operator": ["inventory:read", "vm:operate", "assets:manage", "reports:export", "notifications:own", "session:own"],
    "analyst": ["inventory:read", "security:summary:read", "security:raw:read", "alerts:triage", "incidents:manage", "simulations:manage", "reports:export", "notifications:own", "session:own"],
    "viewer": ["inventory:read", "security:summary:read", "notifications:own", "session:own"],
}


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.UniqueConstraint("name", name="uq_roles_name"),
    )
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.UniqueConstraint("code", name="uq_permissions_code"),
    )
    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permission_id", sa.Integer(), sa.ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("length(username) BETWEEN 3 AND 64", name="ck_users_username_length"),
        sa.CheckConstraint("length(display_name) BETWEEN 1 AND 120", name="ck_users_display_name_length"),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index("ix_users_active", "users", ["active"])
    op.create_table(
        "sessions",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("token_hash", name="uq_sessions_token_hash"),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_expires_at", "sessions", ["expires_at"])
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=True),
        sa.Column("result", sa.String(length=24), nullable=False),
        sa.Column("details_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])
    op.create_table(
        "legacy_vms",
        sa.Column("id", sa.String(length=128), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("hypervisor", sa.Text(), nullable=False),
        sa.Column("os", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("cpu", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("memory_gb", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("ip_address", sa.Text(), nullable=False, server_default=""),
        sa.Column("ref", sa.Text(), nullable=False, server_default=""),
        sa.Column("network", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.Text(), nullable=False),
    )
    op.create_table(
        "legacy_alerts",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("source_key", sa.String(length=255), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("agent", sa.Text(), nullable=False),
        sa.Column("rule_id", sa.Text(), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source_ip", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.UniqueConstraint("source_key", name="uq_legacy_alerts_source_key"),
    )
    op.create_index("ix_legacy_alerts_status_created_at", "legacy_alerts", ["status", "created_at"])
    op.create_table(
        "legacy_audit_logs",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target", sa.Text(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
    )
    op.create_index("ix_legacy_audit_logs_created_at", "legacy_audit_logs", ["created_at"])
    op.create_table(
        "legacy_import_batches",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("row_counts", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("source_sha256", name="uq_legacy_import_batches_source_sha256"),
    )

    roles = sa.table("roles", sa.column("id", sa.Integer()), sa.column("name", sa.String()))
    permissions = sa.table("permissions", sa.column("id", sa.Integer()), sa.column("code", sa.String()))
    role_permissions = sa.table(
        "role_permissions", sa.column("role_id", sa.Integer()), sa.column("permission_id", sa.Integer())
    )
    role_rows = [{"id": index, "name": name} for index, name in enumerate(ROLE_PERMISSIONS, 1)]
    permission_rows = [{"id": index, "code": code} for index, code in enumerate(PERMISSIONS, 1)]
    permission_ids = {row["code"]: row["id"] for row in permission_rows}
    mapping_rows = [
        {"role_id": role_index, "permission_id": permission_ids[code]}
        for role_index, role_name in enumerate(ROLE_PERMISSIONS, 1)
        for code in ROLE_PERMISSIONS[role_name]
    ]
    op.bulk_insert(roles, role_rows)
    op.bulk_insert(permissions, permission_rows)
    op.bulk_insert(role_permissions, mapping_rows)


def downgrade() -> None:
    op.drop_table("legacy_import_batches")
    op.drop_index("ix_legacy_audit_logs_created_at", table_name="legacy_audit_logs")
    op.drop_table("legacy_audit_logs")
    op.drop_index("ix_legacy_alerts_status_created_at", table_name="legacy_alerts")
    op.drop_table("legacy_alerts")
    op.drop_table("legacy_vms")
    op.drop_index("ix_audit_logs_actor_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_sessions_expires_at", table_name="sessions")
    op.drop_index("ix_sessions_user_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_index("ix_users_active", table_name="users")
    op.drop_table("users")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
