"""Exchange rates to INR."""


def rate_to_inr(fx, currency, day):
    """Rate to convert an amount in `currency` on `day` into INR."""
    if currency == "INR":
        return 1.0
    rates = fx[(fx["currency"] == currency) & (fx["date"] <= day)].sort_values("date")
    # rates are only published on working days, so take the most recent one we have
    return float(rates["rate_to_inr"].iloc[-1])
