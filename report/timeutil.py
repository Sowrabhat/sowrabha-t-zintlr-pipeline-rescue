"""India reporting dates from the UTC instants used for the catalogue join."""

from datetime import timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def report_days(order_times):
    return order_times.dt.tz_convert(IST).dt.date
