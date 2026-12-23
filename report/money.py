"""Money helpers."""


def line_amount_inr(qty, unit_price, rate):
    """Keep fractional rupees until the report totals are formatted."""

    return qty * unit_price * rate