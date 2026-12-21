"""Index published rates by currency for backward date lookups."""

from bisect import bisect_right


def rate_lookup(fx):
    # ISO dates have calendar order. Keep rates aligned with the sorted dates.
    history = {}
    for currency, rows in fx.sort_values("date", kind="stable").groupby("currency"):
        history[currency] = (rows["date"].tolist(), rows["rate_to_inr"].tolist())

    def rate(currency, day):
        if currency == "INR":
            return 1
        dates, rates = history.get(currency, ([], []))
        index = bisect_right(dates, day) - 1
        if index < 0:
            raise ValueError(f"No rate for {currency} on or before {day}")
        return rates[index]

    return rate
