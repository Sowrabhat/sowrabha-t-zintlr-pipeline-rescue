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


def test_category_at_order_time(tmp_path):
    products = [(SKU, WHEN, "Kettle", "Kitchen"),
                (SKU, "2026-01-08T00:00:00Z", "Kettle", "Home")]
    orders = [
        line(1, "A", "2026-01-10T05:59:59Z", SKU, 1, "10"),
        line(1, "B", WHEN, SKU, 1, "20"),
        line(1, "C", "2026-01-07T00:00:00Z", SKU, 1, "30"),
    ]
    daily, _, s = run_report(tmp_path, orders, products)
    assert (s["lines_counted"], s["unknown_category_lines"]) == (3, 1)
    assert [(r["category"], r["revenue_inr"]) for r in daily] == [
        ("UNKNOWN", "30.00"), ("Home", "10.00"), ("Kitchen", "20.00")]


def test_rate_on_or_before_india_day(tmp_path):
    fx = [("2026-01-12", "USD", "90"), ("2026-01-09", "USD", "85"),
          ("2026-01-08", "USD", "80"), ("2026-01-10", "EUR", "99")]
    orders = [
        line(1, "A", "2026-01-08T18:30:00Z", SKU, 1, "1", "USD"),
        line(1, "B", WHEN, SKU, 2, "1", "USD"),
    ]
    daily, _, s = run_report(tmp_path, orders, fx=fx)
    assert [r["revenue_inr"] for r in daily] == ["85.00", "170.00"]
    assert s["revenue_inr"] == 255


def test_keep_fractional_rupees(tmp_path):
    orders = [line(1, "A", WHEN, SKU, 3, "199.99"), line(2, "A", WHEN, SKU, 1, "0.50")]
    daily, top, s = run_report(tmp_path, orders)
    assert s["revenue_inr"] == 600.47
    assert daily[0]["revenue_inr"] == top[0]["revenue_inr"] == "600.47"


def test_rank_before_rounding(tmp_path):
    # Both display as 1.00. The larger unrounded total must win.
    orders = [line(1, "A", WHEN, "A", 1, "1"), line(1, "B", WHEN, "B", 1, "0.01", "EUR")]
    products = [(sku, WHEN, sku, "Home") for sku in ("A", "B")]
    _, top, _ = run_report(tmp_path, orders, products, [("2026-01-09", "EUR", "100.4")])
    assert [r["sku"] for r in top] == ["B", "A"]
    assert [r["revenue_inr"] for r in top] == ["1.00", "1.00"]


def test_csv_escaping(tmp_path):
    products = [('K,1', WHEN, 'Kettle', 'Home, "Kitchen"')]
    daily, top, _ = run_report(tmp_path, [line(1, "A", WHEN, "K,1", 1, "50")], products)
    assert daily[0]["category"] == 'Home, "Kitchen"'
    assert top[0]["sku"] == "K,1"


def test_exact_decimal_tie(tmp_path):
    orders = [line(1, "X", WHEN, "A", 1, "0.30"), line(2, "X", WHEN, "B", 1, "0.10"),
              line(3, "X", WHEN, "B", 1, "0.20")]
    products = [(sku, WHEN, sku, "Home") for sku in ("A", "B")]
    _, top, _ = run_report(tmp_path, orders, products)
    assert [r["sku"] for r in top] == ["A", "B"]
    assert [r["revenue_inr"] for r in top] == ["0.30", "0.30"]


def test_no_sales_or_empty_catalogue(tmp_path):
    daily, top, s = run_report(tmp_path, [line(1, "X", WHEN, SKU, 1, "2", status="refunded")],
                               products=[], fx=[])
    assert daily == top == []
    assert (s["orders"], s["units"], s["revenue_inr"]) == (0, 0, 0)
    assert s["first_day"] is s["last_day"] is None


def test_top_twenty_and_cumulative_fractions(tmp_path):
    orders = [line(i, "A", WHEN, f"P{i:02}", 1, "0.01", "USD") for i in range(21)]
    daily, top, s = run_report(tmp_path, orders, products=[], fx=[("2026-01-09", "USD", "85.4")])
    assert [r["sku"] for r in top] == [f"P{i:02}" for i in range(20)]
    assert top[-1]["rank"] == "20"
    assert daily[0]["orders"] == "1"
    assert daily[0]["revenue_inr"] == "17.93"
    assert s["unknown_category_lines"] == 21


def test_empty_orders_with_nonempty_catalogue(tmp_path):
    daily, top, s = run_report(tmp_path, [])
    assert daily == top == []
    assert s["rows_read"] == s["lines"] == s["orders"] == 0
