"""Exchange rates to INR."""


def rate_to_inr(fx, currency, day):
    """Use the latest rate available on or before the order's India day."""

    if currency == "INR":
        return 1

    rates = fx[
        (fx["currency"] == currency) &
        (fx["date"] <= day)
    ]

    if rates.empty:
        raise ValueError(
            f"No {currency} rate on or before {day}"
        )

    rates = rates.sort_values("date")

    return rates["rate_to_inr"].iloc[-1]