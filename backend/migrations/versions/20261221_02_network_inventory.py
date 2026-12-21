"""Add persisted network, interface and IP address inventory."""

import os

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261221_02"
down_revision = "20261221_01"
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
    expected: dict[str, tuple[bool, bool, bool, bool]] = {}
    for name in ("networks", "network_interfaces", "ip_addresses"):
        table = f"{schema}.{preparer.quote(name)}"
        op.execute(f"REVOKE ALL PRIVILEGES ON TABLE {table} FROM PUBLIC, {role}")
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {table} TO {role}")
        expected[name] = (True, True, True, True)
        sequence = connection.execute(
            sa.text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
            {"table_name": f"{schema_name}.{name}"},
        ).scalar_one_or_none()
        if sequence:
            qualified = ".".join(preparer.quote(part) for part in sequence.split("."))
            op.execute(f"REVOKE ALL PRIVILEGES ON SEQUENCE {qualified} FROM PUBLIC, {role}")
            op.execute(f"GRANT USAGE ON SEQUENCE {qualified} TO {role}")

    for name, privileges in expected.items():
        effective = connection.execute(
            sa.text(
                "SELECT has_table_privilege(:role,:table,'SELECT'), "
                "has_table_privilege(:role,:table,'INSERT'), "
                "has_table_privilege(:role,:table,'UPDATE'), "
                "has_table_privilege(:role,:table,'DELETE'), "
                "has_schema_privilege(:role,:schema,'CREATE')"
            ),
            {"role": runtime_role, "table": f"{schema_name}.{name}", "schema": schema_name},
        ).one()
        if tuple(effective[:4]) != privileges or effective[4]:
            raise RuntimeError(f"Runtime grants on {name} do not match the network inventory least-privilege policy.")


def upgrade() -> None:
    _validate_roles_and_owner()
    op.create_table(
        "networks",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("cidr", postgresql.CIDR(), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("gateway", postgresql.INET(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_networks_name"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 120", name="ck_networks_network_name_length"),
        sa.CheckConstraint("length(kind) BETWEEN 1 AND 32", name="ck_networks_network_kind_length"),
    )
    op.create_index("ix_networks_cidr", "networks", ["cidr"])
    op.create_table(
        "network_interfaces",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("vm_id", sa.Integer(), sa.ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("network_id", sa.Integer(), sa.ForeignKey("networks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("id", "network_id", name="uq_network_interfaces_id_network"),
        sa.UniqueConstraint("vm_id", "name", name="uq_network_interfaces_vm_name"),
        sa.CheckConstraint("length(name) BETWEEN 1 AND 128", name="ck_network_interfaces_network_interface_name_length"),
    )
    op.create_index("ix_network_interfaces_network", "network_interfaces", ["network_id"])
    op.create_index("ix_network_interfaces_vm", "network_interfaces", ["vm_id"])
    op.create_table(
        "ip_addresses",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("interface_id", sa.Integer(), nullable=False),
        sa.Column("network_id", sa.Integer(), nullable=False),
        sa.Column("address", postgresql.INET(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["interface_id", "network_id"],
            ["network_interfaces.id", "network_interfaces.network_id"],
            ondelete="RESTRICT",
            name="fk_ip_addresses_interface_network",
        ),
        sa.ForeignKeyConstraint(["network_id"], ["networks.id"], ondelete="RESTRICT", name="fk_ip_addresses_network"),
        sa.UniqueConstraint("network_id", "address", name="uq_ip_addresses_network_address"),
    )
    op.create_index("ix_ip_addresses_interface", "ip_addresses", ["interface_id"])

    connection = op.get_bind()
    connection.execute(sa.text("INSERT INTO permissions (code) VALUES ('networks:manage') ON CONFLICT (code) DO NOTHING"))
    connection.execute(
        sa.text(
            "INSERT INTO role_permissions (role_id, permission_id) "
            "SELECT r.id, p.id FROM roles r CROSS JOIN permissions p "
            "WHERE r.name IN ('admin', 'operator') AND p.code='networks:manage' "
            "ON CONFLICT DO NOTHING"
        )
    )
    roles = set(connection.execute(sa.text("SELECT name FROM roles WHERE name IN ('admin','operator')")).scalars())
    if roles != {"admin", "operator"}:
        raise RuntimeError("The expected admin and operator roles must exist before network permissions are granted.")
    _grant_runtime_access()


def downgrade() -> None:
    raise RuntimeError("Network inventory contains operator-managed records; use a reviewed forward correction instead of downgrade.")
