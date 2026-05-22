"""local admin password

Revision ID: 20260516_0003
Revises: 20260515_0002
Create Date: 2026-05-16
"""
from alembic import op
import sqlalchemy as sa

revision = "20260516_0003"
down_revision = "20260515_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "password_hash")
