"""Money helpers."""


def line_amount_inr(qty, unit_price, rate):
    # finance reports in rupees
    return int(qty * unit_price * rate)
