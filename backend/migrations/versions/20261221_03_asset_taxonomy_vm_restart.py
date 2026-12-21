"""Add managed asset groups/tags and the safe durable VM restart action.

Revision ID: 20261221_03
Revises: 20261221_02
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "20261221_03"
down_revision = "20261221_02"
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

    for name in ("asset_groups", "asset_tags", "asset_tag_links"):
        table = f"{schema}.{preparer.quote(name)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC, {role}")
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {table} TO {role}")

    assets = f"{schema}.{preparer.quote('assets')}"
    op.execute(f"GRANT UPDATE (group_id) ON TABLE {assets} TO {role}")

    for name in ("asset_groups", "asset_tags"):
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{name}"},
        ).scalar_one_or_none()
        if sequence:
            qualified = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified} TO {role}")

    for name in ("asset_groups", "asset_tags", "asset_tag_links"):
        table = f"{schema_name}.{name}"
        effective = connection.execute(
            sa.text(
                "SELECT has_table_privilege(:role,:table,'SELECT'), "
                "has_table_privilege(:role,:table,'INSERT'), "
                "has_table_privilege(:role,:table,'UPDATE'), "
                "has_table_privilege(:role,:table,'DELETE'), "
                "has_schema_privilege(:role,:schema,'CREATE')"
            ),
            {"role": runtime_role, "table": table, "schema": schema_name},
        ).one()
        if tuple(effective[:4]) != (True, True, True, True) or effective[4]:
            raise RuntimeError(f"Runtime grants on {name} do not match the asset inventory policy.")
    if not connection.scalar(
        sa.text("SELECT has_column_privilege(:role,:table,'group_id','UPDATE')"),
        {"role": runtime_role, "table": f"{schema_name}.assets"},
    ):
        raise RuntimeError("The runtime role cannot update the asset group association.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.create_table(
        "asset_groups",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_asset_groups_name"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 120", name="asset_group_name_length"),
    )
    op.create_table(
        "asset_tags",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_asset_tags_name"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 64", name="asset_tag_name_length"),
    )
    op.add_column("assets", sa.Column("group_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_assets_group_id_asset_groups", "assets", "asset_groups", ["group_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index("ix_assets_group_id", "assets", ["group_id"])
    op.create_table(
        "asset_tag_links",
        sa.Column("asset_id", sa.Integer(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], name="fk_asset_tag_links_asset_id_assets", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["tag_id"], ["asset_tags.id"], name="fk_asset_tag_links_tag_id_asset_tags", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("asset_id", "tag_id", name="pk_asset_tag_links"),
    )
    op.create_index("ix_asset_tag_links_tag_id", "asset_tag_links", ["tag_id"])

    op.drop_constraint("ck_vm_jobs_vm_job_action_supported", "vm_jobs", type_="check")
    op.create_check_constraint(
        "ck_vm_jobs_vm_job_action_supported",
        "vm_jobs",
        "action IN ('start', 'graceful_shutdown', 'suspend', 'resume', 'restart')",
    )
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Asset taxonomy and VM job history are operator-managed; use a reviewed forward migration.")
