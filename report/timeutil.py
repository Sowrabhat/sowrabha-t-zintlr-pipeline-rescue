"""Time helpers for converting UTC order timestamps to India time."""

from datetime import datetime, timedelta, timezone

TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

IST = timezone(timedelta(hours=5, minutes=30))


def parse_utc(ts):
    return datetime.strptime(
        ts, TS_FORMAT
    ).replace(tzinfo=timezone.utc)


def report_day(ts):
    """Return the order's calendar date in India."""

    return parse_utc(ts).astimezone(IST).date().isoformat()