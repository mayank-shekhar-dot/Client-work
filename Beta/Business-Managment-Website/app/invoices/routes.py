from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timezone
from decimal import Decimal
from io import BytesIO
import re
from uuid import uuid4

from flask import Blueprint, flash, redirect, render_template, request, session, url_for, send_file
from sqlalchemy import or_, select

from app.extensions import db
from app.auth.models import User
from app.invoices.models import Invoice, InvoiceItem
from app.products.models import Product
from app.invoices.calculations import calculate_line, money, round_total
from app.tax import GST_STATES, validate_gstin

invoices = Blueprint("invoices", __name__, url_prefix="/invoices")

SORT_OPTIONS = {
    "newest": Invoice.created_at.desc(),
    "oldest": Invoice.created_at.asc(),
    "customer_asc": Invoice.customer_name.asc(),
    "customer_desc": Invoice.customer_name.desc(),
    "total_high": Invoice.total.desc(),
    "total_low": Invoice.total.asc(),
}


def _current_user_id():
    user_id = session.get("user_id")
    if not user_id or db.session.get(User, user_id) is None:
        session.clear()
        return None
    return user_id


def _login_or_redirect():
    if _current_user_id():
        return None
    flash("Please log in to view invoices.", "error")
    return redirect(url_for("auth.login_page"))


def _parse_date(value: str, *, end_of_day: bool = False):
    if not value:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return datetime.combine(parsed, time.max if end_of_day else time.min, tzinfo=timezone.utc)


def _invoice_number() -> str:
    """Human-readable, collision-resistant number which is safe across requests."""
    return f"INV-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:6].upper()}"


@invoices.route("/", methods=["GET"])
def invoice_list():
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response

    user_id = _current_user_id()
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip().lower()
    date_from_value = request.args.get("date_from", "").strip()
    date_to_value = request.args.get("date_to", "").strip()
    sort = request.args.get("sort", "newest").strip()

    statement = select(Invoice).where(Invoice.user_id == user_id)
    if search:
        term = f"%{search}%"
        statement = statement.where(
            or_(
                Invoice.invoice_number.ilike(term),
                Invoice.customer_name.ilike(term),
                Invoice.customer_email.ilike(term),
            )
        )
    if status != "all":
        statement = statement.where(Invoice.status == status)

    date_from = _parse_date(date_from_value)
    date_to = _parse_date(date_to_value, end_of_day=True)
    if date_from:
        statement = statement.where(Invoice.created_at >= date_from)
    if date_to:
        statement = statement.where(Invoice.created_at <= date_to)

    statement = statement.order_by(SORT_OPTIONS.get(sort, SORT_OPTIONS["newest"]))
    invoice_list = db.session.scalars(statement).all()
    statuses = db.session.scalars(
        select(Invoice.status).where(Invoice.user_id == user_id).distinct().order_by(Invoice.status)
    ).all()
    filters = {"q": search, "status": status, "date_from": date_from_value, "date_to": date_to_value, "sort": sort}
    return render_template("invoices.html", invoices=invoice_list, statuses=statuses, filters=filters)


@invoices.route("/new", methods=["GET", "POST"])
def new_invoice():
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response

    user_id = _current_user_id()
    user = db.session.get(User, user_id)
    available_products = db.session.scalars(
        select(Product).where(Product.user_id == user_id).order_by(Product.name.asc())
    ).all()

    if request.method == "POST":
        customer_name = request.form.get("customer_name", "").strip()
        customer_email = request.form.get("customer_email", "").strip() or None
        customer_phone = request.form.get("customer_phone", "").strip() or None
        customer_address = request.form.get("customer_address", "").strip() or None
        customer_gstin = request.form.get("customer_gstin", "").strip().upper() or None
        customer_state = request.form.get("customer_state", "").strip() or None
        customer_state_code = request.form.get("customer_state_code", "").strip() or None
        raw_due_date = request.form.get("due_date", "").strip()
        try:
            due_date = date.fromisoformat(raw_due_date) if raw_due_date else None
        except ValueError:
            flash("Due date must be a valid date.", "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)
        raw_reverse_charge = request.form.get("reverse_charge", "no").strip().lower()
        if raw_reverse_charge not in {"yes", "no"}:
            flash("Reverse Charge must be either Yes or No.", "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)
        reverse_charge = raw_reverse_charge == "yes"
        invoice_type = request.form.get("invoice_type", "normal").strip().lower()
        if invoice_type not in {"normal", "gst"}:
            invoice_type = "normal"
        if invoice_type == "gst" and not user.gst_registered:
            flash("GST Tax Invoices are available only after GST registration is enabled in Business Settings.", "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)
        gstin_error = validate_gstin(customer_gstin, customer_state_code) if customer_gstin else None
        if gstin_error:
            flash(gstin_error, "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)
        raw_product_ids = request.form.getlist("product_id")
        raw_quantities = request.form.getlist("quantity")
        raw_discounts = request.form.getlist("discount")
        raw_gst_rates = request.form.getlist("gst_rate")

        line_requests = []
        errors = []
        if not customer_name:
            errors.append("Customer name is required.")
        if not raw_product_ids or len(raw_product_ids) != len(raw_quantities):
            errors.append("Add at least one product and quantity.")

        for raw_product_id, raw_quantity in zip(raw_product_ids, raw_quantities):
            try:
                product_id = int(raw_product_id)
                quantity = int(raw_quantity)
            except (TypeError, ValueError):
                errors.append("Each invoice line needs a valid product and whole-number quantity.")
                break
            if product_id <= 0 or quantity <= 0:
                errors.append("Each invoice quantity must be a whole number greater than zero.")
                break
            line_requests.append((product_id, quantity))

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)

        requested_quantities = Counter()
        for product_id, quantity in line_requests:
            requested_quantities[product_id] += quantity

        try:
            # Row locks make the stock check and reduction atomic on databases that support them.
            locked_products = db.session.scalars(
                select(Product)
                .where(Product.user_id == user_id, Product.id.in_(requested_quantities))
                .order_by(Product.id)
                .with_for_update()
            ).all()
            product_by_id = {product.id: product for product in locked_products}
            missing = set(requested_quantities) - set(product_by_id)
            if missing:
                raise ValueError("One or more selected products are no longer available.")

            shortages = [
                f"{product_by_id[product_id].name} (requested {quantity}, available {product_by_id[product_id].stock_quantity})"
                for product_id, quantity in requested_quantities.items()
                if product_by_id[product_id].stock_quantity < quantity
            ]
            if shortages:
                raise ValueError("Insufficient stock: " + "; ".join(shortages) + ".")

            invoice = Invoice(
                user_id=user_id,
                invoice_number=_invoice_number(),
                customer_name=customer_name,
                customer_email=customer_email,
                customer_phone=customer_phone,
                customer_address=customer_address,
                customer_gstin=customer_gstin,
                customer_state=customer_state,
                customer_state_code=customer_state_code,
                due_date=due_date,
                reverse_charge=reverse_charge if invoice_type == "gst" else False,
                invoice_type=invoice_type,
                supplier_name=user.gst_legal_name if invoice_type == "gst" else user.business_name,
                supplier_trade_name=user.gst_trade_name if invoice_type == "gst" else None,
                supplier_address=user.gst_registered_address if invoice_type == "gst" else user.business_address,
                supplier_gstin=user.gstin if invoice_type == "gst" else None,
                supplier_state=user.gst_state if invoice_type == "gst" else user.business_state,
                supplier_state_code=user.gst_state_code if invoice_type == "gst" else None,
                place_of_supply=customer_state,
                status="issued",
            )
            db.session.add(invoice)

            subtotal = taxable_total = total_discount = cgst = sgst = igst = Decimal("0.00")
            intra_state = bool(customer_state_code and user.gst_state_code and customer_state_code == user.gst_state_code)
            for index, (product_id, quantity) in enumerate(line_requests):
                product = product_by_id[product_id]
                try:
                    discount = Decimal((raw_discounts[index] if index < len(raw_discounts) else "0") or "0")
                    # Match the form preview: an empty GST field means use the
                    # GST rate saved on the selected product. An explicitly
                    # entered rate still overrides the product default.
                    raw_gst_rate = raw_gst_rates[index] if index < len(raw_gst_rates) else ""
                    gst_rate = Decimal(raw_gst_rate or str(product.gst_rate or "0"))
                    calculated = calculate_line(quantity, product.unit_price, discount, gst_rate, intra_state, invoice_type == "gst")
                except (ArithmeticError, ValueError, TypeError):
                    raise ValueError(f"Invoice line {index + 1} has invalid quantity, discount, price, or GST rate. Enter non-negative numbers and keep discount below the line value.")
                # Subtotal is the pre-tax, pre-discount line value. GST is
                # shown separately in the invoice totals below.
                subtotal += calculated["taxable_value"] + calculated["discount"]
                taxable_total += calculated["taxable_value"]
                total_discount += calculated["discount"]
                cgst += calculated["cgst"]
                sgst += calculated["sgst"]
                igst += calculated["igst"]
                invoice.items.append(
                    InvoiceItem(
                        product_id=product.id,
                        product_name=product.name,
                        quantity=calculated["quantity"],
                        hsn_sac=product.hsn_sac, unit=product.unit,
                        purchase_price=product.purchase_price,
                        unit_price=calculated["unit_price"], discount=calculated["discount"],
                        taxable_value=calculated["taxable_value"], gst_rate=calculated["gst_rate"],
                        cgst=calculated["cgst"], sgst=calculated["sgst"], igst=calculated["igst"],
                        line_total=calculated["line_total"],
                    )
                )

            for product_id, quantity in requested_quantities.items():
                product_by_id[product_id].stock_quantity -= quantity

            invoice.subtotal = subtotal
            invoice.subtotal_discount = total_discount
            invoice.taxable_value = taxable_total
            invoice.cgst, invoice.sgst, invoice.igst = cgst, sgst, igst
            invoice.total = round_total(taxable_total + cgst + sgst + igst)
            payment_methods = {"cash", "upi", "card", "net_banking", "credit", "other"}
            payment_details = []
            paid_total = Decimal("0.00")
            entered_total = Decimal("0.00")
            for method, raw_amount in zip(request.form.getlist("payment_method"), request.form.getlist("payment_amount")):
                method = method.strip().lower()
                if not raw_amount.strip():
                    continue
                try:
                    amount = money(Decimal(raw_amount))
                except (ArithmeticError, ValueError, TypeError):
                    raise ValueError("Every payment amount must be a valid non-negative number.")
                if method not in payment_methods or amount < 0:
                    raise ValueError("Select a valid payment method and enter a non-negative amount.")
                if amount:
                    payment_details.append({"method": method, "amount": str(amount)})
                    entered_total += amount
                    if method != "credit":
                        paid_total += amount
            # Compare using the same whole-rupee total shown to the user. This
            # also keeps older invoices with two-decimal totals compatible.
            entered_total = money(entered_total)
            invoice.total = round_total(invoice.total)
            if round_total(entered_total) > invoice.total:
                raise ValueError("Payment amounts cannot be greater than the invoice total.")
            invoice.payment_details = payment_details
            invoice.amount_paid = money(paid_total)
            invoice.balance_due = money(invoice.total - paid_total)
            invoice.status = "paid" if invoice.balance_due == 0 else ("partially_paid" if invoice.amount_paid else "credit")
            db.session.commit()
        except ValueError as error:
            db.session.rollback()
            flash(str(error), "error")
            return render_template("invoice_form.html", products=available_products, form_data=request.form, user=user)
        except Exception:
            db.session.rollback()
            raise

        flash(f"Invoice {invoice.invoice_number} created and stock updated.", "success")
        return redirect(url_for("invoices.invoice_list"))

    return render_template("invoice_form.html", products=available_products, form_data={}, user=user, gst_states=GST_STATES)


@invoices.route("/credits", methods=["GET"])
def credits():
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response
    credit_invoices = db.session.scalars(
        select(Invoice).where(Invoice.user_id == _current_user_id(), Invoice.balance_due > 0)
        .order_by(Invoice.created_at.desc())
    ).all()
    return render_template("credits.html", invoices=credit_invoices)


@invoices.route("/<int:invoice_id>/payment", methods=["POST"])
def record_payment(invoice_id):
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response
    invoice = db.session.scalar(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.user_id == _current_user_id())
    )
    if invoice is None:
        flash("Invoice not found.", "error")
        return redirect(url_for("invoices.credits"))
    try:
        amount = money(Decimal(request.form.get("payment_amount", "0") or "0"))
    except (ArithmeticError, ValueError, TypeError):
        flash("Enter a valid payment amount.", "error")
        return redirect(url_for("invoices.credits"))
    method = request.form.get("payment_method", "").strip().lower()
    if method not in {"cash", "upi", "card", "net_banking", "other"}:
        flash("Select a valid payment method.", "error")
        return redirect(url_for("invoices.credits"))
    if amount <= 0:
        flash("Payment amount must be greater than zero.", "error")
        return redirect(url_for("invoices.credits"))
    rounded_total = round_total(invoice.total)
    if invoice.total != rounded_total:
        invoice.total = rounded_total
        invoice.balance_due = money(max(Decimal("0.00"), rounded_total - invoice.amount_paid))
    if amount > invoice.balance_due:
        flash("Payment amount cannot be greater than the remaining credit.", "error")
        return redirect(url_for("invoices.credits"))
    details = list(invoice.payment_details or [])
    details.append({"method": method, "amount": str(amount), "paid_at": datetime.now(timezone.utc).isoformat()})
    invoice.payment_details = details
    invoice.amount_paid = money(invoice.amount_paid + amount)
    invoice.balance_due = money(invoice.total - invoice.amount_paid)
    invoice.status = "paid" if invoice.balance_due == 0 else "partially_paid"
    db.session.commit()
    flash(f"Payment of {amount:.2f} recorded for {invoice.invoice_number}.", "success")
    return redirect(url_for("invoices.credits"))


@invoices.route("/<int:invoice_id>", methods=["GET"])
def invoice_detail(invoice_id):
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response

    invoice = db.session.scalar(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.user_id == _current_user_id())
    )
    if invoice is None:
        flash("Invoice not found.", "error")
        return redirect(url_for("invoices.invoice_list"))
    return render_template("invoice_detail.html", invoice=invoice)


@invoices.route("/<int:invoice_id>/pdf", methods=["GET"])
def invoice_pdf(invoice_id):
    redirect_response = _login_or_redirect()
    if redirect_response:
        return redirect_response
    invoice = db.session.scalar(select(Invoice).where(Invoice.id == invoice_id, Invoice.user_id == _current_user_id()))
    if invoice is None:
        flash("Invoice not found.", "error")
        return redirect(url_for("invoices.invoice_list"))
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = [Paragraph("GST TAX INVOICE" if invoice.invoice_type == "gst" else "INVOICE", styles["Title"]),
             Paragraph(f"<b>{invoice.supplier_name or 'Business'}</b><br/>{invoice.supplier_address or ''}<br/>GSTIN: {invoice.supplier_gstin or 'Not applicable'}", styles["Normal"]), Spacer(1, 14),
             Paragraph(f"Invoice no: <b>{invoice.invoice_number}</b> &nbsp;&nbsp; Date: {invoice.created_at:%d %b %Y}", styles["Normal"]),
             Paragraph(f"Bill to: <b>{invoice.customer_name}</b><br/>{invoice.customer_address or ''}<br/>GSTIN: {invoice.customer_gstin or 'Not provided'}<br/>Place of supply: {invoice.place_of_supply or '—'}", styles["Normal"]), Spacer(1, 14)]
    rows = [["#", "Description", "HSN/SAC", "Qty", "Rate", "Discount", "Taxable", "GST %", "CGST", "SGST", "IGST", "Total"]]
    for n, item in enumerate(invoice.items, 1):
        rows.append([n, item.product_name, item.hsn_sac or "—", str(item.quantity), f"{item.unit_price:.2f}", f"{item.taxable_value:.2f}", f"{item.cgst:.2f}", f"{item.sgst:.2f}", f"{item.igst:.2f}", f"{item.line_total:.2f}"])
    rows = [["#", "Description", "HSN/SAC", "Qty", "Rate", "Discount", "Taxable", "GST %", "CGST", "SGST", "IGST", "Total"]] + [[n, item.product_name, item.hsn_sac or "-", str(item.quantity), f"{item.unit_price:.2f}", f"{item.discount:.2f}", f"{item.taxable_value:.2f}", f"{item.gst_rate:.2f}", f"{item.cgst:.2f}", f"{item.sgst:.2f}", f"{item.igst:.2f}", f"{item.line_total:.2f}"] for n, item in enumerate(invoice.items, 1)]
    table = Table(rows, repeatRows=1, colWidths=[16, 86, 40, 25, 39, 43, 46, 35, 38, 38, 38, 49])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#cbd5e1")), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]), ("FONTSIZE", (0, 0), (-1, -1), 6), ("ALIGN", (3, 1), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    story += [table, Spacer(1, 12), Paragraph(f"Subtotal: {invoice.subtotal:.2f}<br/>Discount: {invoice.subtotal_discount:.2f}<br/>CGST: {invoice.cgst:.2f} &nbsp; SGST/UTGST: {invoice.sgst:.2f} &nbsp; IGST: {invoice.igst:.2f}<br/><b>Grand total: {invoice.total:.2f}</b><br/>Balance due: {invoice.balance_due:.2f}", styles["Normal"]), Spacer(1, 24), Paragraph("Authorized signatory", styles["Normal"])]
    # Recompose the PDF into the requested GST form structure while retaining
    # the site's navy/blue visual language.
    form_header = Table([[Paragraph(f"<font size=18 color='#172554'><b>{invoice.supplier_name or 'Business'}</b></font><br/>{invoice.supplier_address or 'Business address not provided'}<br/>GSTIN: <b>{invoice.supplier_gstin or 'Not applicable'}</b>", styles["Normal"]), Paragraph(f"<font size=19 color='#172554'><b>{'TAX INVOICE' if invoice.invoice_type == 'gst' else 'INVOICE'}</b></font><br/><b>Invoice No.:</b> {invoice.invoice_number}<br/><b>Invoice Date:</b> {invoice.created_at:%d-%b-%Y}", styles["Normal"])]], colWidths=[315, 208], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (1, 0), (1, 0), "RIGHT"), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")), ("BOX", (0, 0), (-1, -1), .8, colors.HexColor("#2563eb")), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 12), ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]))
    customer_panel = Table([[Paragraph(f"<b>CUSTOMER DETAIL</b><br/><b>Name:</b> {invoice.customer_name}<br/><b>Address:</b> {invoice.customer_address or 'Not provided'}<br/><b>Phone:</b> {invoice.customer_phone or 'Not provided'}<br/><b>GSTIN:</b> {invoice.customer_gstin or 'Not provided'}<br/><b>Place of supply:</b> {invoice.place_of_supply or 'Not provided'} {invoice.customer_state_code or ''}", styles["Normal"]), Paragraph(f"<b>INVOICE DETAILS</b><br/><b>Invoice No.:</b> {invoice.invoice_number}<br/><b>Invoice Date:</b> {invoice.created_at:%d-%b-%Y}<br/><b>Due Date:</b> {invoice.due_date.strftime('%d-%b-%Y') if invoice.due_date else 'Not specified'}<br/><b>Reverse Charge:</b> {'Yes' if invoice.reverse_charge else 'No'}", styles["Normal"])]], colWidths=[315, 208], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#64748b")), ("INNERGRID", (0, 0), (-1, -1), .6, colors.HexColor("#64748b")), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    summary = Table([[Paragraph(f"<b>Total in words:</b> INR {invoice.total:.2f} only<br/><br/><b>Payment information</b><br/>Amount paid: {invoice.amount_paid:.2f}<br/>Balance due: {invoice.balance_due:.2f}<br/><br/><b>Terms and conditions</b><br/>Goods/services supplied as described above. Subject to applicable business terms.", styles["Normal"]), Paragraph(f"<b>Taxable Amount:</b> {invoice.taxable_value:.2f}<br/><b>CGST:</b> {invoice.cgst:.2f}<br/><b>SGST/UTGST:</b> {invoice.sgst:.2f}<br/><b>IGST:</b> {invoice.igst:.2f}<br/><br/><font size=13><b>Total Amount After Tax: {invoice.total:.2f}</b></font><br/><br/>For {invoice.supplier_name or 'Business'}<br/><br/><br/><b>Authorized Signatory</b>", styles["Normal"])]], colWidths=[315, 208], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), .7, colors.HexColor("#64748b")), ("INNERGRID", (0, 0), (-1, -1), .7, colors.HexColor("#64748b")), ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#f8fafc")), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    story = [form_header, Spacer(1, 10), customer_panel, Spacer(1, 14), table, Spacer(1, 10), summary]
    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=f"{invoice.invoice_number}.pdf")
