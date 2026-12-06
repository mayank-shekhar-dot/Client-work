from decimal import Decimal, ROUND_HALF_UP

MONEY = Decimal("0.01")

def money(value):
    return Decimal(str(value)).quantize(MONEY, rounding=ROUND_HALF_UP)

def round_total(value):
    """Round the invoice grand total to the nearest whole rupee."""
    return Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

def calculate_line(quantity, unit_price, discount, rate, intra_state, gst_enabled):
    quantity = Decimal(str(quantity))
    unit_price, discount, rate = money(unit_price), money(discount), Decimal(str(rate))
    if quantity <= 0 or unit_price < 0 or discount < 0 or rate < 0 or rate > 100:
        raise ValueError("Quantity, price, discount, and GST rate must be valid non-negative values.")
    gross = money(quantity * unit_price)
    if discount > gross:
        raise ValueError("Discount cannot exceed the line value.")
    taxable = money(gross - discount)
    total_tax = money(taxable * rate / Decimal("100")) if gst_enabled else Decimal("0.00")
    cgst = sgst = igst = Decimal("0.00")
    if gst_enabled:
        if intra_state:
            cgst = money(total_tax / 2)
            sgst = money(total_tax - cgst)
        else:
            igst = total_tax
    return {"quantity": quantity, "unit_price": unit_price, "discount": discount,
            "taxable_value": taxable, "gst_rate": rate, "cgst": cgst,
            "sgst": sgst, "igst": igst, "line_total": money(taxable + total_tax)}
