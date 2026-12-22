"""Product catalogue: adds name and category to each order line."""


def attach_products(lines, products):

    merged = lines.merge(
        products[["sku", "product_name", "category"]],
        on="sku",
        how="left"
    )

    merged["category"] = merged["category"].fillna("UNKNOWN")

    return merged