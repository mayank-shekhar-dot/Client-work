from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from app.extensions import db


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    invoice_number = db.Column(db.String(32), nullable=False, unique=True, index=True)
    customer_name = db.Column(db.String(160), nullable=False, index=True)
    customer_email = db.Column(db.String(255), nullable=True, index=True)
    customer_phone = db.Column(db.String(32), nullable=True)
    invoice_type = db.Column(db.String(20), nullable=False, default="normal")
    customer_address = db.Column(db.String(255), nullable=True)
    customer_gstin = db.Column(db.String(15), nullable=True)
    customer_state = db.Column(db.String(100), nullable=True)
    customer_state_code = db.Column(db.String(2), nullable=True)
    place_of_supply = db.Column(db.String(100), nullable=True)
    due_date = db.Column(db.Date, nullable=True)
    reverse_charge = db.Column(db.Boolean, nullable=False, default=False)
    supplier_name = db.Column(db.String(160), nullable=True)
    supplier_trade_name = db.Column(db.String(160), nullable=True)
    supplier_address = db.Column(db.String(255), nullable=True)
    supplier_gstin = db.Column(db.String(15), nullable=True)
    supplier_state = db.Column(db.String(100), nullable=True)
    supplier_state_code = db.Column(db.String(2), nullable=True)
    subtotal_discount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    taxable_value = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    cgst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    sgst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    igst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    amount_paid = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    balance_due = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    payment_details = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(20), nullable=False, default="issued", index=True)
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    total = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), index=True)

    items = db.relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceItem.id")

    __table_args__ = (
        db.CheckConstraint("subtotal >= 0", name="ck_invoices_subtotal_non_negative"),
        db.CheckConstraint("total >= 0", name="ck_invoices_total_non_negative"),
    )


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    product_name = db.Column(db.String(160), nullable=False)
    hsn_sac = db.Column(db.String(20), nullable=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit = db.Column(db.String(32), nullable=False, default="unit")
    purchase_price = db.Column(db.Numeric(12, 2), nullable=True)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    discount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    taxable_value = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    gst_rate = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    cgst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    sgst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    igst = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    invoice = db.relationship("Invoice", back_populates="items")
    product = db.relationship("Product")

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"),
        db.CheckConstraint("unit_price >= 0", name="ck_invoice_items_price_non_negative"),
        db.CheckConstraint("line_total >= 0", name="ck_invoice_items_total_non_negative"),
    )
