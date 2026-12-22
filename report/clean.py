"""Which order lines count for revenue."""

REVENUE_STATUSES = ("paid", "shipped", "delivered")


def countable_lines(orders):
    """Check the status of the last row for each order line."""

    latest = orders.drop_duplicates(
        subset="order_line_id",
        keep="last"
    )

    return latest[
        latest["status"].isin(REVENUE_STATUSES)
    ]


def duplicate_rows(orders):
    """How many rows repeat an order_line_id that came earlier in the file."""

    return len(orders) - orders["order_line_id"].nunique()