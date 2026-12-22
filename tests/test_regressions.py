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

def test_only_settled_statuses(tmp_path):
    orders = [
        line(1, "A", WHEN, SKU, 1, "100.00", status="paid"),
        line(1, "B", WHEN, SKU, 1, "200.00", status="shipped"),
        line(1, "C", WHEN, SKU, 1, "300.00", status="delivered"),
        line(1, "D", WHEN, SKU, 1, "400.00", status="paid"),
        line(1, "D", WHEN, SKU, 1, "400.00", status="refunded"),
        line(1, "E", WHEN, SKU, 1, "500.00", status="payment_pending"),
        line(1, "F", WHEN, SKU, 1, "600.00", status="cancelled"),
        line(1, "G", WHEN, SKU, 1, "700.00", status="unknown"),
    ]

    daily, top, summary = run_report(tmp_path, orders)

    assert summary["revenue_inr"] == 600
    assert summary["lines"] == 7
    assert summary["lines_counted"] == 3
    assert summary["lines_not_counted"] == 4
    assert summary["orders"] == 3
    assert daily[0]["revenue_inr"] == "600.00"
    assert top[0]["revenue_inr"] == "600.00"