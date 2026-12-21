"""Attach the catalogue version in effect at the order instant."""

import pandas as pd


def attach_products(lines, products):
    # merge_asof requires global time order, even when matching within SKU.
    orders = lines.assign(order_time=pd.to_datetime(lines["ordered_at"], utc=True))
    versions = products.assign(start=pd.to_datetime(products["valid_from"], utc=True))
    merged = pd.merge_asof(
        orders.sort_values("order_time"),
        versions[["sku", "start", "category"]].sort_values("start", kind="stable"),
        left_on="order_time", right_on="start", by="sku", direction="backward",
    )
    merged["category"] = merged["category"].fillna("UNKNOWN")
    return merged
