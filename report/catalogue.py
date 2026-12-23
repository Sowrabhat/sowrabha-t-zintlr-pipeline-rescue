"""Match each order line to the product version valid at order time."""

import pandas as pd


def attach_products(lines, products):
    orders = lines.assign(
        order_time=pd.to_datetime(
            lines["ordered_at"], utc=True
        )
    )

    if orders.empty or products.empty:
        return orders.assign(
            product_name=None,
            category="UNKNOWN"
        )

    versions = products.assign(
        start=pd.to_datetime(
            products["valid_from"], utc=True
        )
    )

    merged = pd.merge_asof(
        orders.sort_values("order_time"),
        versions.sort_values("start", kind="stable"),
        left_on="order_time",
        right_on="start",
        by="sku",
        direction="backward",
        allow_exact_matches=True,
    )

    merged["category"] = merged["category"].fillna("UNKNOWN")

    return merged