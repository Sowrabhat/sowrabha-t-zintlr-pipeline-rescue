"""Which order lines count for revenue."""

# lines in these states are not revenue
EXCLUDED_STATUSES = ("cancelled", "canceled", "refund")


def countable_lines(orders):
    """Order lines that count for revenue."""
    latest = orders.drop_duplicates("order_line_id", keep="last")
    return latest[~latest["status"].isin(EXCLUDED_STATUSES)]


def duplicate_rows(orders):
    """How many rows repeat an order_line_id that came earlier in the file."""
    return len(orders) - orders["order_line_id"].nunique()
