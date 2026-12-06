from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func, select

from app.auth.models import User
from app.extensions import db
from app.invoices.models import Invoice, InvoiceItem


analytics = Blueprint("analytic", __name__, url_prefix="/analytics")


def _period_bounds(period, end_date):
    if period == "today":
        start_date = end_date
    elif period == "week":
        start_date = end_date - timedelta(days=end_date.weekday())
    else:
        start_date = end_date.replace(day=1)
    length = (end_date - start_date).days + 1
    previous_end = start_date - timedelta(days=1)
    previous_start = previous_end - timedelta(days=length - 1)
    return (
        start_date,
        datetime.combine(start_date, time.min, tzinfo=timezone.utc),
        datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc),
        datetime.combine(previous_start, time.min, tzinfo=timezone.utc),
        datetime.combine(previous_end + timedelta(days=1), time.min, tzinfo=timezone.utc),
    )


def _metrics(user_id, start_at, end_at):
    invoices = db.session.scalars(select(Invoice).where(
        Invoice.user_id == user_id, Invoice.created_at >= start_at, Invoice.created_at < end_at
    )).all()
    revenue = sum((invoice.total or Decimal("0.00") for invoice in invoices), Decimal("0.00"))
    item_rows = db.session.execute(select(InvoiceItem).join(Invoice).where(
        Invoice.user_id == user_id, Invoice.created_at >= start_at, Invoice.created_at < end_at
    )).scalars()
    profit = sum(((item.unit_price - (item.purchase_price or Decimal("0.00"))) * item.quantity for item in item_rows), Decimal("0.00"))
    outstanding = db.session.scalar(select(func.coalesce(func.sum(Invoice.balance_due), 0)).where(
        Invoice.user_id == user_id, Invoice.balance_due > 0
    )) or Decimal("0.00")
    period_outstanding = sum(
        (invoice.balance_due or Decimal("0.00") for invoice in invoices if invoice.balance_due and invoice.balance_due > 0),
        Decimal("0.00"),
    )
    return {
        "revenue": revenue,
        "profit": profit,
        "orders": len(invoices),
        "average_order_value": revenue / len(invoices) if invoices else Decimal("0.00"),
        "outstanding_credit": outstanding,
        "period_outstanding": period_outstanding,
    }


def _change(current, previous):
    if not previous:
        return None
    return ((current - previous) / abs(previous)) * 100


def _spark_points(values):
    if len(values) == 1:
        return "2,20 158,20"
    maximum = max(values) or 1
    step = 156 / (len(values) - 1)
    return " ".join(f"{2 + index * step:.1f},{36 - (value / maximum) * 30:.1f}" for index, value in enumerate(values))


def _percent(part, total):
    return round(float(part / total * 100), 1) if total else 0


@analytics.route("/", methods=["GET"])
def home_page():
    user_id = session.get("user_id")
    if not user_id or db.session.get(User, user_id) is None:
        session.clear()
        flash("Please log in to view analytics.", "error")
        return redirect(url_for("auth.login_page"))

    period = request.args.get("period", "today").strip().lower()
    if period not in {"today", "week", "month"}:
        period = "today"
    today = datetime.now(timezone.utc).date()
    start_date, start_at, end_at, previous_start_at, previous_end_at = _period_bounds(period, today)
    current = _metrics(user_id, start_at, end_at)
    previous = _metrics(user_id, previous_start_at, previous_end_at)

    invoices = db.session.scalars(select(Invoice).where(
        Invoice.user_id == user_id, Invoice.created_at >= start_at, Invoice.created_at < end_at
    )).all()
    daily_revenue = defaultdict(Decimal)
    for invoice in invoices:
        created_at = invoice.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        daily_revenue[created_at.astimezone(timezone.utc).date()] += invoice.total or Decimal("0.00")
    spark_dates = [start_date + timedelta(days=offset) for offset in range((today - start_date).days + 1)]
    revenue_spark = [float(daily_revenue[day]) for day in spark_dates] or [0]
    spark_points = _spark_points(revenue_spark)
    cards = [
        {"title": "Total Revenue", "value": current["revenue"], "change": _change(current["revenue"], previous["revenue"]), "color": "violet", "spark_points": spark_points},
        {"title": "Total Profit", "value": current["profit"], "change": _change(current["profit"], previous["profit"]), "color": "green", "spark_points": spark_points},
        {"title": "Orders", "value": current["orders"], "change": _change(current["orders"], previous["orders"]), "color": "orange", "spark_points": spark_points},
        {"title": "Average Order Value", "value": current["average_order_value"], "change": _change(current["average_order_value"], previous["average_order_value"]), "color": "blue", "spark_points": spark_points},
        {"title": "Outstanding Credit", "value": current["outstanding_credit"], "change": _change(current["period_outstanding"], previous["period_outstanding"]), "color": "pink", "spark_points": spark_points},
    ]

    items = db.session.execute(select(InvoiceItem).join(Invoice).where(
        Invoice.user_id == user_id, Invoice.created_at >= start_at, Invoice.created_at < end_at
    )).scalars().all()
    product_stats = defaultdict(lambda: {"units": 0, "revenue": Decimal("0.00"), "profit": Decimal("0.00")})
    for item in items:
        stats = product_stats[item.product_name]
        stats["units"] += item.quantity
        stats["revenue"] += item.unit_price * item.quantity
        stats["profit"] += (item.unit_price - (item.purchase_price or Decimal("0.00"))) * item.quantity
    product_performance = sorted(product_stats.items(), key=lambda entry: entry[1]["revenue"], reverse=True)[:6]
    total_category_revenue = sum((stats["revenue"] for stats in product_stats.values()), Decimal("0.00"))
    categories = [{"name": name, "revenue": stats["revenue"], "percent": _percent(stats["revenue"], total_category_revenue)}
                  for name, stats in sorted(product_stats.items(), key=lambda entry: entry[1]["revenue"], reverse=True)[:5]]
    donut_colors = ["#635bff", "#22c55e", "#fb923c", "#38bdf8", "#cbd5e1"]
    offset = 0
    donut_segments = []
    for index, category in enumerate(categories):
        end = offset + category["percent"]
        donut_segments.append(f"{donut_colors[index]} {offset}% {end}%")
        offset = end
    donut_style = ", ".join(donut_segments) or "#e2e8f0 0 100%"

    all_customer_invoices = db.session.scalars(select(Invoice).where(Invoice.user_id == user_id).order_by(Invoice.created_at.asc())).all()
    first_customer_dates = {}
    for invoice in all_customer_invoices:
        first_customer_dates.setdefault(invoice.customer_name, invoice.created_at)
    customer_names = {invoice.customer_name for invoice in invoices}
    new_customers = sum(1 for name in customer_names if first_customer_dates.get(name) and first_customer_dates[name] >= start_at)
    repeat_customers = max(0, len(customer_names) - new_customers)
    customer_stats = {
        "total": len(customer_names), "new": new_customers, "repeat": repeat_customers,
        "repeat_rate": _percent(repeat_customers, len(customer_names)),
    }

    credit_given = sum((invoice.total for invoice in all_customer_invoices if invoice.balance_due > 0), Decimal("0.00"))
    credit_collected = sum((invoice.amount_paid for invoice in all_customer_invoices), Decimal("0.00"))
    overdue = sum((invoice.balance_due for invoice in all_customer_invoices
                   if invoice.balance_due > 0 and invoice.due_date and invoice.due_date < today), Decimal("0.00"))
    credit_stats = {"given": credit_given, "collected": credit_collected,
                    "outstanding": current["outstanding_credit"], "overdue": overdue,
                    "collection_rate": _percent(credit_collected, credit_given)}

    heatmap = [[0 for _ in range(7)] for _ in range(4)]
    for invoice in invoices:
        created_at = invoice.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        hour_bucket = min(3, max(0, (created_at.hour - 8) // 3))
        heatmap[hour_bucket][created_at.weekday()] += 1
    insights = []
    if current["revenue"]:
        insights.append(("Revenue is active", f"Sales generated ₹{current['revenue']:,.2f} in this period."))
    if product_performance:
        insights.append(("Top product", f"{product_performance[0][0]} is your best-selling product."))
    if current["profit"]:
        insights.append(("Profit opportunity", f"Recorded product profit is ₹{current['profit']:,.2f}."))
    if current["outstanding_credit"]:
        insights.append(("Credit reminder", f"₹{current['outstanding_credit']:,.2f} remains outstanding."))
    if not insights:
        insights.append(("No sales data yet", "Create an invoice to start seeing business insights."))

    return render_template("analytics.html", period=period, cards=cards,
                           revenue_series=revenue_spark, categories=categories,
                           donut_style=donut_style,
                           product_performance=product_performance, customer_stats=customer_stats,
                           credit_stats=credit_stats, heatmap=heatmap, insights=insights)
