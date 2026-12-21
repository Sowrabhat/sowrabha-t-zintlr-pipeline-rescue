"""Exercise the same CLI and CSV fixtures as the supplied tests."""

from test_existing import line, run_report

WHEN = "2026-01-10T06:00:00Z"
SKU = "SKU-1001"


def test_last_row_per_line(tmp_path):
    orders = [
        line(1, "A", WHEN, SKU, 5, "10"),
        line(2, "A", WHEN, SKU, 1, "10"),
        line(1, "A", WHEN, SKU, 1, "10", status="shipped"),
        line(1, "A", WHEN, SKU, 1, "10", status="delivered"),
        line(1, "B", WHEN, SKU, 1, "10"),
        line(1, "B", WHEN, SKU, 1, "10", status="cancelled"),
    ]
    daily, _, s = run_report(tmp_path, orders)
    assert (s["rows_read"], s["duplicate_rows"], s["lines"]) == (6, 3, 3)
    assert (s["lines_counted"], s["lines_not_counted"]) == (2, 1)
    assert (s["orders"], s["units"], s["revenue_inr"]) == (1, 2, 20)
    assert daily[0]["orders"] == "1"


def test_only_settled_statuses(tmp_path):
    states = ["refunded", "cancelled", "payment_pending", "other", "paid", "shipped", "delivered"]
    orders = [line(1, str(i), WHEN, SKU, 1, "10", status=s) for i, s in enumerate(states)]
    _, _, s = run_report(tmp_path, orders)
    assert (s["lines_counted"], s["lines_not_counted"], s["revenue_inr"]) == (3, 4, 30)


def test_india_midnight(tmp_path):
    orders = [
        line(1, "A", "2026-02-01T18:29:59Z", SKU, 1, "10"),
        line(1, "B", "2026-02-01T18:30:00Z", SKU, 1, "20"),
    ]
    daily, _, s = run_report(tmp_path, orders)
    assert [(r["day"], r["revenue_inr"]) for r in daily] == [
        ("2026-02-01", "10.00"), ("2026-02-02", "20.00")]
    assert (s["first_day"], s["last_day"]) == ("2026-02-01", "2026-02-02")


def test_unlisted_sku(tmp_path):
    daily, top, s = run_report(tmp_path, [line(1, "A", WHEN, "MISSING", 1, "15")])
    assert s["unknown_category_lines"] == 1
    assert daily[0]["category"] == "UNKNOWN"
    assert top[0]["sku"] == "MISSING"
