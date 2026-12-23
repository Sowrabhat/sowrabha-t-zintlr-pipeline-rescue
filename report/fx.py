"""Look up the latest available exchange rate for each currency."""

from bisect import bisect_right


def build_rate_index(fx):

    index = {}

    ordered = fx.sort_values("date", kind="stable")

    for currency, rows in ordered.groupby("currency"):

        dates = rows["date"].tolist()

        rates = rows["rate_to_inr"].tolist()

        index[currency] = (dates, rates)

    return index


def rate_to_inr(index, currency, day):

    if currency == "INR":
        return 1

    if currency not in index:
        raise ValueError(f"No rates for {currency}")

    dates, rates = index[currency]

    position = bisect_right(dates, day) - 1

    if position < 0:
        raise ValueError(
            f"No {currency} rate on or before {day}"
        )

    return rates[position]