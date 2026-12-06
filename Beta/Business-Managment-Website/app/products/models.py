from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db


class Product(db.Model):
    """A stock-tracked product owned by one account."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    sku = db.Column(db.String(80), nullable=True)
    hsn_sac = db.Column(db.String(20), nullable=True)
    gst_rate = db.Column(db.Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    unit = db.Column(db.String(32), nullable=False, default="unit")
    purchase_price = db.Column(db.Numeric(12, 2), nullable=True)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        db.UniqueConstraint("user_id", "sku", name="uq_products_user_sku"),
        db.CheckConstraint("stock_quantity >= 0", name="ck_products_stock_non_negative"),
        db.CheckConstraint("unit_price >= 0", name="ck_products_price_non_negative"),
        db.CheckConstraint("purchase_price IS NULL OR purchase_price >= 0", name="ck_products_purchase_price_non_negative"),
        db.CheckConstraint("gst_rate >= 0 AND gst_rate <= 100", name="ck_products_gst_rate_valid"),
    )
