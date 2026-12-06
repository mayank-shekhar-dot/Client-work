"""Store product and invoice-item purchase prices for profit reporting."""
from alembic import op
import sqlalchemy as sa


revision = "f7a4c2d9e8b1"
down_revision = "d8f2b3a5c9e1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("products", sa.Column("purchase_price", sa.Numeric(12, 2), nullable=True))
    op.add_column("invoice_items", sa.Column("purchase_price", sa.Numeric(12, 2), nullable=True))


def downgrade():
    op.drop_column("invoice_items", "purchase_price")
    op.drop_column("products", "purchase_price")
