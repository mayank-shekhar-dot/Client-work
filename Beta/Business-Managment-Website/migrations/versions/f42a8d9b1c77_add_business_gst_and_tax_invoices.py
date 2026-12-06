"""Add business profile, optional GST settings, and invoice tax snapshots."""
from alembic import op
import sqlalchemy as sa

revision = "f42a8d9b1c77"
down_revision = "e93d1c5b7f42"
branch_labels = None
depends_on = None

def upgrade():
    user_columns = [
        ("business_name", sa.String(160)), ("business_address", sa.String(255)),
        ("business_city", sa.String(100)), ("business_state", sa.String(100)),
        ("business_pincode", sa.String(12)), ("phone_primary", sa.String(32)),
        ("phone_secondary", sa.String(32)), ("phone_tertiary", sa.String(32)),
        ("gst_registered", sa.Boolean(), False), ("gstin", sa.String(15)),
        ("gst_legal_name", sa.String(160)), ("gst_trade_name", sa.String(160)),
        ("gst_registered_address", sa.String(255)), ("gst_state", sa.String(100)),
        ("gst_state_code", sa.String(2)), ("gst_registration_type", sa.String(40)),
    ]
    for entry in user_columns:
        name, kind, *default = entry
        op.add_column("users", sa.Column(name, kind, nullable=False if name == "gst_registered" else True,
                                          server_default=sa.false() if default else None))
    op.add_column("products", sa.Column("hsn_sac", sa.String(20), nullable=True))
    op.add_column("products", sa.Column("gst_rate", sa.Numeric(5, 2), nullable=False, server_default="0"))
    op.add_column("products", sa.Column("unit", sa.String(32), nullable=False, server_default="unit"))
    invoice_columns = [
        ("invoice_type", sa.String(20), "normal"), ("customer_address", sa.String(255), None),
        ("customer_gstin", sa.String(15), None), ("customer_state", sa.String(100), None),
        ("customer_state_code", sa.String(2), None), ("place_of_supply", sa.String(100), None),
        ("reverse_charge", sa.Boolean(), False), ("supplier_name", sa.String(160), None),
        ("supplier_trade_name", sa.String(160), None), ("supplier_address", sa.String(255), None),
        ("supplier_gstin", sa.String(15), None), ("supplier_state", sa.String(100), None),
        ("supplier_state_code", sa.String(2), None),
        ("subtotal_discount", sa.Numeric(12, 2), "0"), ("taxable_value", sa.Numeric(12, 2), "0"),
        ("cgst", sa.Numeric(12, 2), "0"), ("sgst", sa.Numeric(12, 2), "0"),
        ("igst", sa.Numeric(12, 2), "0"), ("amount_paid", sa.Numeric(12, 2), "0"),
        ("balance_due", sa.Numeric(12, 2), "0"),
    ]
    for name, kind, default in invoice_columns:
        op.add_column("invoices", sa.Column(name, kind, nullable=False if default is not None else True,
                                             server_default=sa.false() if default is False else default))
    item_columns = [
        ("hsn_sac", sa.String(20), None), ("unit", sa.String(32), "unit"),
        ("discount", sa.Numeric(12, 2), "0"), ("taxable_value", sa.Numeric(12, 2), "0"),
        ("gst_rate", sa.Numeric(5, 2), "0"), ("cgst", sa.Numeric(12, 2), "0"),
        ("sgst", sa.Numeric(12, 2), "0"), ("igst", sa.Numeric(12, 2), "0"),
    ]
    for name, kind, default in item_columns:
        op.add_column("invoice_items", sa.Column(name, kind, nullable=False if default is not None else True,
                                                  server_default=default))
def downgrade():
    for name in ("igst", "sgst", "cgst", "gst_rate", "taxable_value", "discount", "unit", "hsn_sac"):
        op.drop_column("invoice_items", name)
    for name in ("balance_due", "amount_paid", "igst", "sgst", "cgst", "taxable_value", "subtotal_discount", "supplier_state_code", "supplier_state", "supplier_gstin", "supplier_address", "supplier_trade_name", "supplier_name", "reverse_charge", "place_of_supply", "customer_state_code", "customer_state", "customer_gstin", "customer_address", "invoice_type"):
        op.drop_column("invoices", name)
    for name in ("unit", "gst_rate", "hsn_sac"):
        op.drop_column("products", name)
    for name in ("gst_registration_type", "gst_state_code", "gst_state", "gst_registered_address", "gst_trade_name", "gst_legal_name", "gstin", "gst_registered", "phone_tertiary", "phone_secondary", "phone_primary", "business_pincode", "business_state", "business_city", "business_address", "business_name"):
        op.drop_column("users", name)
