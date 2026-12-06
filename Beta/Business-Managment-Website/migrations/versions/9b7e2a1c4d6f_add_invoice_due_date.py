"""Add optional due date to invoices."""
from alembic import op
import sqlalchemy as sa

revision = "9b7e2a1c4d6f"
down_revision = "f42a8d9b1c77"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoices", sa.Column("due_date", sa.Date(), nullable=True))


def downgrade():
    op.drop_column("invoices", "due_date")
