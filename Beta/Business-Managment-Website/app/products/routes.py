from __future__ import annotations

from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.auth.models import User
from app.invoices.models import InvoiceItem
from app.products.models import Product

products = Blueprint("products", __name__)


def _current_user_id():
    user_id = session.get("user_id")
    if not user_id or db.session.get(User, user_id) is None:
        session.clear()
        return None
    return user_id


def _product_values_from_form():
    """Validate and return editable product values from the request."""
    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip() or None
    hsn_sac = request.form.get("hsn_sac", "").strip() or None
    unit = request.form.get("unit", "unit").strip() or "unit"
    try:
        stock_quantity = int(request.form.get("stock_quantity", ""))
        purchase_price = Decimal(request.form.get("purchase_price", ""))
        unit_price = Decimal(request.form.get("unit_price", ""))
        gst_rate = Decimal(request.form.get("gst_rate", "0") or "0")
    except (ValueError, InvalidOperation):
        flash("Enter a whole stock quantity and valid purchase and selling prices.", "error")
        return None
    if not name:
        flash("Product name is required.", "error")
        return None
    if not purchase_price.is_finite() or not unit_price.is_finite():
        flash("Enter valid purchase and selling prices.", "error")
        return None
    if stock_quantity < 0 or purchase_price < 0 or unit_price < 0 or gst_rate < 0 or gst_rate > 100:
        flash("Stock quantity and prices cannot be negative.", "error")
        return None
    return name, sku, stock_quantity, purchase_price, unit_price, hsn_sac, unit, gst_rate


def _product_integrity_error(error):
    """Show a precise message instead of treating every database error as an SKU conflict."""
    current_app.logger.exception("Unable to save product", exc_info=error)
    constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
    if constraint == "uq_products_user_sku":
        flash("That SKU is already used by one of your products.", "error")
    else:
        flash("Unable to save the product. Check the values and try again.", "error")


@products.route("/inventory", methods=["GET", "POST"])
def inventory_page():
    user_id = _current_user_id()
    if not user_id:
        flash("Please log in to manage inventory.", "error")
        return redirect(url_for("auth.login_page"))

    if request.method == "POST":
        values = _product_values_from_form()
        if values:
            name, sku, stock_quantity, purchase_price, unit_price, hsn_sac, unit, gst_rate = values
            db.session.add(Product(user_id=user_id, name=name, sku=sku, stock_quantity=stock_quantity, purchase_price=purchase_price, unit_price=unit_price, hsn_sac=hsn_sac, unit=unit, gst_rate=gst_rate))
            try:
                db.session.commit()
            except IntegrityError as error:
                db.session.rollback()
                _product_integrity_error(error)
            else:
                flash("Product added to inventory.", "success")
                return redirect(url_for("products.inventory_page"))

    product_list = db.session.scalars(
        select(Product).where(Product.user_id == user_id).order_by(Product.name.asc())
    ).all()
    return render_template("inventory.html", products=product_list)


@products.route("/inventory/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    user_id = _current_user_id()
    if not user_id:
        flash("Please log in to manage inventory.", "error")
        return redirect(url_for("auth.login_page"))
    product = db.session.scalar(select(Product).where(Product.id == product_id, Product.user_id == user_id))
    if product is None:
        flash("Product not found.", "error")
        return redirect(url_for("products.inventory_page"))
    if request.method == "POST":
        values = _product_values_from_form()
        if values:
            product.name, product.sku, product.stock_quantity, product.purchase_price, product.unit_price, product.hsn_sac, product.unit, product.gst_rate = values
            try:
                db.session.commit()
            except IntegrityError as error:
                db.session.rollback()
                _product_integrity_error(error)
            else:
                flash("Product updated.", "success")
                return redirect(url_for("products.inventory_page"))
    return render_template("product_form.html", product=product)


@products.route("/inventory/<int:product_id>/delete", methods=["POST"])
def delete_product(product_id):
    user_id = _current_user_id()
    if not user_id:
        flash("Please log in to manage inventory.", "error")
        return redirect(url_for("auth.login_page"))
    product = db.session.scalar(select(Product).where(Product.id == product_id, Product.user_id == user_id))
    if product is None:
        flash("Product not found.", "error")
    elif db.session.scalar(select(InvoiceItem.id).where(InvoiceItem.product_id == product.id).limit(1)):
        flash("This product is used by an invoice and cannot be deleted.", "error")
    else:
        db.session.delete(product)
        db.session.commit()
        flash("Product deleted.", "success")
    return redirect(url_for("products.inventory_page"))
