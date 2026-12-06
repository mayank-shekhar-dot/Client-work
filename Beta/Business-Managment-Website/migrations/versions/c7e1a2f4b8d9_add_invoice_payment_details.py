"""Store split invoice payment methods."""
from alembic import op
import sqlalchemy as sa

revision = "c7e1a2f4b8d9"
down_revision = "9b7e2a1c4d6f"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoices", sa.Column("payment_details", sa.JSON(), nullable=True))
    op.execute("UPDATE invoices SET payment_details = '[]' WHERE payment_details IS NULL")
    with op.batch_alter_table("invoices") as batch_op:
        batch_op.alter_column("payment_details", nullable=False, server_default="[]")


def downgrade():
    op.drop_column("invoices", "payment_details")
