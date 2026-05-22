"""admin settings notifications

Revision ID: 20260516_0005
Revises: 20260516_0004
Create Date: 2026-05-16
"""
from alembic import op
import sqlalchemy as sa

revision = "20260516_0005"
down_revision = "20260516_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "branches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_branches_name", "branches", ["name"], unique=True)
    op.create_table(
        "priority_slas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("priority", sa.String(40), nullable=False),
        sa.Column("response_hours", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_priority_slas_priority", "priority_slas", ["priority"], unique=True)


def downgrade() -> None:
    op.drop_table("priority_slas")
    op.drop_table("branches")
