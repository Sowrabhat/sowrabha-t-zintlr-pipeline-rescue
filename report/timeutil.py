"""Time helpers. ordered_at in the export is always UTC, e.g. 2026-01-15T19:12:03Z."""

from datetime import datetime, timedelta, timezone

TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
IST = timezone(timedelta(hours=5, minutes=30))


def parse_utc(ts):
    return datetime.strptime(ts, TS_FORMAT).replace(tzinfo=timezone.utc)


def report_day(ts):
    """The India-time day (YYYY-MM-DD) an order belongs to."""
    return parse_utc(ts).astimezone(IST).date().isoformat()
