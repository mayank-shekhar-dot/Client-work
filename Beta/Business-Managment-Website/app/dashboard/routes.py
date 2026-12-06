from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func, select

from app.auth.models import User
from app.extensions import db
from app.invoices.models import Invoice, InvoiceItem
from app.products.models import Product

dashboard = Blueprint("dashboard", __name__, url_prefix="/dashboard")

@dashboard.route("/", methods=["GET"])
def dashboard_page():
    user_id = session.get("user_id")
    if not user_id or db.session.get(User, user_id) is None:
        session.clear()
        flash("Please log in to access your dashboard.", "error")
        return redirect(url_for("auth.login_page"))

    period = request.args.get("period", "today").strip().lower()
    if period not in {"today", "week", "month"}:
        period = "today"

    today = datetime.now(timezone.utc).date()
    if period == "today":
        start_date = today
    elif period == "week":
        start_date = today - timedelta(days=today.weekday())
    else:
        start_date = today.replace(day=1)
    end_date = today
    start_at = datetime.combine(start_date, time.min, tzinfo=timezone.utc)
    end_at = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)

    period_invoice_filter = (
        Invoice.user_id == user_id,
        Invoice.created_at >= start_at,
        Invoice.created_at < end_at,
    )
    total_sales = db.session.scalar(
        select(func.coalesce(func.sum(Invoice.total), 0)).where(*period_invoice_filter)
    ) or Decimal("0.00")
    outstanding_credit = db.session.scalar(
        select(func.coalesce(func.sum(Invoice.balance_due), 0)).where(
            Invoice.user_id == user_id,
            Invoice.balance_due > 0,
        )
    ) or Decimal("0.00")
    total_products = db.session.scalar(
        select(func.count(Product.id)).where(Product.user_id == user_id)
    ) or 0
    low_stock_items = db.session.scalar(
        select(func.count(Product.id)).where(
            Product.user_id == user_id,
            Product.stock_quantity <= 5,
        )
    ) or 0

    period_invoices = db.session.scalars(
        select(Invoice)
        .where(*period_invoice_filter)
        .order_by(Invoice.created_at.asc())
    ).all()
    sales_by_date = defaultdict(Decimal)
    for invoice in period_invoices:
        created_at = invoice.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        sales_by_date[created_at.astimezone(timezone.utc).date()] += invoice.total or Decimal("0.00")
    chart_dates = [start_date + timedelta(days=offset) for offset in range((end_date - start_date).days + 1)]
    chart_values = [sales_by_date[chart_date] for chart_date in chart_dates]
    chart_max = max(chart_values or [Decimal("0.00")])
    chart_labels = [chart_date.strftime("%d %b") for chart_date in chart_dates]
    chart_data = [float(value) for value in chart_values]

    top_selling_products = db.session.execute(
        select(InvoiceItem.product_name, func.sum(InvoiceItem.quantity).label("quantity"))
        .join(Invoice, Invoice.id == InvoiceItem.invoice_id)
        .where(*period_invoice_filter)
        .group_by(InvoiceItem.product_name)
        .order_by(func.sum(InvoiceItem.quantity).desc())
        .limit(5)
    ).all()
    credit_list = db.session.execute(
        select(Invoice.invoice_number, Invoice.customer_name, Invoice.balance_due)
        .where(Invoice.user_id == user_id, Invoice.balance_due > 0)
        .order_by(Invoice.balance_due.desc(), Invoice.created_at.desc())
        .limit(5)
    ).all()
    recent_invoices = db.session.scalars(
        select(Invoice)
        .where(Invoice.user_id == user_id)
        .order_by(Invoice.created_at.desc())
        .limit(5)
    ).all()
    low_stock_list = db.session.scalars(
        select(Product)
        .where(Product.user_id == user_id, Product.stock_quantity <= 5)
        .order_by(Product.stock_quantity.asc(), Product.name.asc())
        .limit(5)
    ).all()

    insights = []
    if total_sales:
        insights.append(f"Sales total {total_sales:.2f} for this period.")
    if low_stock_items:
        label = "product" if low_stock_items == 1 else "products"
        insights.append(f"{low_stock_items} {label} need restocking.")
    if outstanding_credit:
        insights.append(f"Outstanding customer credit is {outstanding_credit:.2f}.")
    if not insights:
        insights.append("No data available")

    return render_template(
        "dashboard.html",
        period=period,
        total_sales=total_sales,
        outstanding_credit=outstanding_credit,
        total_products=total_products,
        low_stock_items=low_stock_items,
        chart_dates=chart_dates,
        chart_values=chart_values,
        chart_max=chart_max,
        chart_labels=chart_labels,
        chart_data=chart_data,
        has_sales_data=bool(period_invoices),
        top_selling_products=top_selling_products,
        credit_list=credit_list,
        recent_invoices=recent_invoices,
        insights=insights,
        low_stock_list=low_stock_list,
    )
