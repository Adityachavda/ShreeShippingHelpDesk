"""username auth flow

Revision ID: 20260515_0002
Revises: 20260515_0001
Create Date: 2026-05-15
"""
from alembic import op
import sqlalchemy as sa

revision = "20260515_0002"
down_revision = "20260515_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("full_name", sa.String(length=160), nullable=True))
    op.add_column("users", sa.Column("phone", sa.String(length=40), nullable=True))
    op.add_column("users", sa.Column("department", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("role", sa.String(length=80), nullable=False, server_default="Employee"))
    op.add_column("users", sa.Column("created_from_bc", sa.Boolean(), nullable=False, server_default=sa.true()))

    conn = op.get_bind()
    conn.execute(sa.text("UPDATE users SET username = bc_username WHERE username IS NULL AND bc_username IS NOT NULL"))
    conn.execute(sa.text("UPDATE users SET username = CONCAT('user-', id) WHERE username IS NULL"))

    op.alter_column("users", "bc_username", existing_type=sa.String(length=120), nullable=True)
    op.alter_column("users", "display_name", existing_type=sa.String(length=160), nullable=True)
    op.alter_column("users", "username", existing_type=sa.String(length=120), nullable=False)
    op.create_unique_constraint("uq_users_username", "users", ["username"])
    op.create_index("ix_users_username", "users", ["username"])
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_department", "users", ["department"])


def downgrade() -> None:
    op.drop_index("ix_users_department", table_name="users")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_constraint("uq_users_username", "users", type_="unique")
    op.drop_column("users", "created_from_bc")
    op.drop_column("users", "role")
    op.drop_column("users", "department")
    op.drop_column("users", "phone")
    op.drop_column("users", "full_name")
    op.drop_column("users", "username")
    op.alter_column("users", "display_name", existing_type=sa.String(length=160), nullable=False)
    op.alter_column("users", "bc_username", existing_type=sa.String(length=120), nullable=False)
