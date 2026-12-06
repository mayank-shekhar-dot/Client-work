"""Add optional customer phone to invoices.

Revision ID: e93d1c5b7f42
Revises: d28c9f4e7a31
"""

from alembic import op
import sqlalchemy as sa


revision = "e93d1c5b7f42"
down_revision = "d28c9f4e7a31"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoices", sa.Column("customer_phone", sa.String(length=32), nullable=True))


def downgrade():
    op.drop_column("invoices", "customer_phone")
