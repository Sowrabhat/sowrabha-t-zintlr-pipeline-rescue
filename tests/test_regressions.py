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
