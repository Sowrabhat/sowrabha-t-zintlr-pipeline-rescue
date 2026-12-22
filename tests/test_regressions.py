from test_existing import line, run_report

WHEN = "2026-01-10T06:00:00Z"
SKU = "SKU-1001"


def test_last_row_per_line(tmp_path):
    orders = [
        line(1, "A", WHEN, SKU, 2, "100.00"),
        line(2, "A", WHEN, SKU, 1, "100.00"),
        line(1, "A", WHEN, SKU, 1, "100.00", status="shipped"),
        line(1, "B", WHEN, SKU, 1, "100.00"),
        line(1, "B", WHEN, SKU, 1, "100.00", status="cancelled"),
    ]

    daily, top, summary = run_report(tmp_path, orders)

    assert summary["revenue_inr"] == 200
    assert summary["rows_read"] == 5
    assert summary["duplicate_rows"] == 2
    assert summary["lines"] == 3
    assert summary["lines_counted"] == 2
    assert summary["lines_not_counted"] == 1
    assert summary["orders"] == 1
    assert summary["units"] == 2
    assert daily[0]["revenue_inr"] == "200.00"
    assert top[0]["revenue_inr"] == "200.00"