"""Exchange rates to INR."""


def rate_to_inr(fx, currency, day):
    """Rate to convert an amount in `currency` on `day` into INR."""
    if currency == "INR":
        return 1
    rates = fx[(fx["currency"] == currency) & (fx["date"] <= day)].sort_values("date")
    if rates.empty:
        raise ValueError(f"No rate for {currency} on or before {day}")
    return rates["rate_to_inr"].iloc[-1]
