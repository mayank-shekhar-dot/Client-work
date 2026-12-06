"""Add optional tip amount to invoices."""
from alembic import op
import sqlalchemy as sa

revision = "d8f2b3a5c9e1"
down_revision = "c7e1a2f4b8d9"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoices", sa.Column("tip_amount", sa.Numeric(12, 2), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("invoices", "tip_amount")
