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

def test_india_midnight(tmp_path):
    orders = [
        line(1, "A", "2026-02-01T18:29:59Z", SKU, 1, "100.00"),
        line(1, "B", "2026-02-01T18:30:00Z", SKU, 1, "200.00"),
    ]

    daily, _, summary = run_report(tmp_path, orders)

    assert [(row["day"], row["revenue_inr"]) for row in daily] == [
        ("2026-02-01", "100.00"),
        ("2026-02-02", "200.00"),
    ]

    assert summary["first_day"] == "2026-02-01"
    assert summary["last_day"] == "2026-02-02"
    assert summary["revenue_inr"] == 300

def test_unlisted_sku(tmp_path):
    orders = [
        line(1, "A", WHEN, "MISSING", 1, "150.00")
    ]

    daily, top, summary = run_report(tmp_path, orders)

    assert summary["revenue_inr"] == 150
    assert summary["unknown_category_lines"] == 1
    assert daily[0]["category"] == "UNKNOWN"
    assert top[0]["sku"] == "MISSING"

def test_category_at_order_time(tmp_path):
    products = [
        (SKU, "2026-02-14T10:00:00Z", "Kettle", "Kitchen"),
        (SKU, "2026-02-01T00:00:00Z", "Kettle", "Home"),
        ("OTHER", "2026-01-01T00:00:00Z", "Novel", "Books"),
    ]

    orders = [
        line(1, "A", "2026-02-14T09:59:59Z", SKU, 1, "100.00"),
        line(1, "B", "2026-02-14T10:00:00Z", SKU, 1, "200.00"),
        line(1, "C", "2026-01-31T08:00:00Z", SKU, 1, "50.00"),
    ]

    daily, top, summary = run_report(
        tmp_path, orders, products=products
    )

    assert summary["revenue_inr"] == 350
    assert summary["unknown_category_lines"] == 1
    assert top[0]["units"] == "3"

    assert [
        (r["category"], r["revenue_inr"])
        for r in daily
    ] == [
        ("UNKNOWN", "50.00"),
        ("Home", "100.00"),
        ("Kitchen", "200.00"),
    ]
def test_rate_on_or_before_india_day(tmp_path):
    fx = [
        ("2026-01-12", "USD", "90.00"),
        ("2026-01-09", "USD", "85.00"),
        ("2026-01-08", "USD", "80.00"),
        ("2026-01-09", "EUR", "99.00"),
    ]

    orders = [
        line(1, "A", "2026-01-08T18:30:00Z", SKU, 1, "1.00", "USD"),
        line(1, "B", "2026-01-10T06:00:00Z", SKU, 2, "1.00", "USD"),
    ]

    daily, _, summary = run_report(
        tmp_path, orders, fx=fx
    )

    assert summary["revenue_inr"] == 255

    assert [
        (r["day"], r["revenue_inr"])
        for r in daily
    ] == [
        ("2026-01-09", "85.00"),
        ("2026-01-10", "170.00"),
    ]

def test_keep_fractional_rupees(tmp_path):
    orders = [
        line(1, "A", WHEN, SKU, 3, "199.99"),
        line(2, "A", WHEN, SKU, 1, "0.50"),
    ]

    daily, top, summary = run_report(tmp_path, orders)

    assert summary["revenue_inr"] == 600.47
    assert summary["units"] == 4
    assert daily[0]["revenue_inr"] == "600.47"
    assert top[0]["revenue_inr"] == "600.47"

def test_rank_before_rounding(tmp_path):
    fx = [("2026-01-09", "USD", "85.0040")]

    orders = [
        line(1, "A", WHEN, "SKU-1001", 1, "85.00", "INR"),
        line(1, "B", WHEN, "SKU-1002", 1, "1.00", "USD"),
    ]

    _, top, _ = run_report(
        tmp_path, orders, fx=fx
    )

    assert [
        (r["rank"], r["sku"], r["revenue_inr"])
        for r in top
    ] == [
        ("1", "SKU-1002", "85.00"),
        ("2", "SKU-1001", "85.00"),
    ]

def test_csv_escaping(tmp_path):
    category = 'Home, "Kitchen"'
    sku = "SKU,42"

    products = [
        (sku, "2026-01-01T00:00:00Z", "Kettle", category)
    ]

    orders = [
        line(1, "A", WHEN, sku, 2, "150.00")
    ]

    daily, top, _ = run_report(
        tmp_path, orders, products=products
    )

    assert daily[0]["category"] == category
    assert top[0]["sku"] == sku
    assert daily[0]["revenue_inr"] == "300.00"
    assert top[0]["revenue_inr"] == "300.00"

def test_exact_decimal_tie(tmp_path):
    orders = [
        line(1, "A", WHEN, "SKU-1001", 1, "0.30"),
        line(2, "A", WHEN, "SKU-1002", 3, "0.10"),
    ]

    _, top, summary = run_report(tmp_path, orders)

    assert [
        (r["sku"], r["revenue_inr"])
        for r in top
    ] == [
        ("SKU-1001", "0.30"),
        ("SKU-1002", "0.30"),
    ]

    assert summary["revenue_inr"] == 0.60