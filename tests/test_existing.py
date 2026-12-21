"""
Existing tests: they check behaviour that ALREADY WORKS, through the command line, on tiny data sets.

They all pass on the current code, but they do NOT catch the problems in ISSUES.md.
Don't edit or delete this file: these tests must keep passing after your changes.
Put your own tests in new files in this folder.
"""

import csv
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PRODUCTS = [
    ("SKU-1001", "2025-06-01T00:00:00Z", "Classic Kettle", "Kitchen"),
    ("SKU-1002", "2025-06-01T00:00:00Z", "Smart Speaker", "Electronics"),
    ("SKU-1003", "2025-06-01T00:00:00Z", "Daily Novel", "Books"),
]
FX = [("2026-01-09", "USD", "85.0000"), ("2026-01-09", "EUR", "99.0000")]


def write(path, header, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def run_report(tmp_path, orders, products=PRODUCTS, fx=FX):
    data, out = tmp_path / "data", tmp_path / "out"
    data.mkdir()
    write(data / "orders.csv",
          ["order_line_id", "order_id", "ordered_at", "sku", "qty", "unit_price", "currency", "status"], orders)
    write(data / "products.csv", ["sku", "valid_from", "product_name", "category"], products)
    write(data / "fx_rates.csv", ["date", "currency", "rate_to_inr"], fx)
    subprocess.run([sys.executable, os.path.join(ROOT, "run_report.py"), str(data), "--out", str(out)],
                   check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    with open(out / "daily_revenue.csv", newline="") as fh:
        daily = list(csv.DictReader(fh))
    with open(out / "top_products.csv", newline="") as fh:
        top = list(csv.DictReader(fh))
    with open(out / "summary.json") as fh:
        summary = json.load(fh)
    return daily, top, summary


def line(n, order, when, sku, qty, price, currency="INR", status="paid"):
    return ("%s-%d" % (order, n), order, when, sku, qty, price, currency, status)


def test_output_files_and_columns(tmp_path):
    daily, top, summary = run_report(tmp_path, [line(1, "O1", "2026-01-10T06:00:00Z", "SKU-1001", 1, "500.00")])
    assert list(daily[0].keys()) == ["day", "category", "orders", "units", "revenue_inr"]
    assert list(top[0].keys()) == ["rank", "sku", "orders", "units", "revenue_inr"]
    assert set(summary) == {"rows_read", "duplicate_rows", "lines", "lines_counted", "lines_not_counted",
                            "unknown_category_lines", "orders", "units", "revenue_inr", "first_day", "last_day"}


def test_daily_numbers_for_a_simple_day(tmp_path):
    orders = [
        line(1, "O1", "2026-01-10T06:00:00Z", "SKU-1001", 2, "250.00"),
        line(2, "O1", "2026-01-10T06:00:00Z", "SKU-1002", 1, "1200.00"),
        line(1, "O2", "2026-01-10T09:30:00Z", "SKU-1001", 1, "300.00"),
    ]
    daily, _, _ = run_report(tmp_path, orders)
    assert [(r["day"], r["category"], int(r["orders"]), int(r["units"]), float(r["revenue_inr"])) for r in daily] == [
        ("2026-01-10", "Electronics", 1, 1, 1200.0),
        ("2026-01-10", "Kitchen", 2, 3, 800.0),
    ]


def test_rows_sorted_by_day_then_category(tmp_path):
    orders = [
        line(1, "O1", "2026-01-11T08:00:00Z", "SKU-1001", 1, "100.00"),
        line(1, "O2", "2026-01-10T08:00:00Z", "SKU-1003", 1, "100.00"),
        line(1, "O3", "2026-01-10T07:00:00Z", "SKU-1002", 1, "100.00"),
    ]
    daily, _, _ = run_report(tmp_path, orders)
    assert [(r["day"], r["category"]) for r in daily] == [
        ("2026-01-10", "Books"), ("2026-01-10", "Electronics"), ("2026-01-11", "Kitchen")]


def test_cancelled_lines_do_not_count(tmp_path):
    orders = [
        line(1, "O1", "2026-01-10T06:00:00Z", "SKU-1001", 1, "500.00"),
        line(1, "O2", "2026-01-10T07:00:00Z", "SKU-1001", 4, "500.00", status="cancelled"),
    ]
    daily, _, summary = run_report(tmp_path, orders)
    assert float(daily[0]["revenue_inr"]) == 500.0
    assert summary["lines_counted"] == 1 and summary["units"] == 1


def test_foreign_currency_is_converted(tmp_path):
    orders = [
        line(1, "O1", "2026-01-09T06:00:00Z", "SKU-1002", 2, "10.00", currency="USD"),
        line(1, "O2", "2026-01-09T07:00:00Z", "SKU-1003", 1, "20.00", currency="EUR"),
    ]
    daily, _, summary = run_report(tmp_path, orders)
    assert {r["category"]: float(r["revenue_inr"]) for r in daily} == {"Books": 1980.0, "Electronics": 1700.0}
    assert summary["revenue_inr"] == 3680.0


def test_top_products_ranked_by_revenue_then_sku(tmp_path):
    orders = [
        line(1, "O1", "2026-01-10T06:00:00Z", "SKU-1003", 1, "700.00"),
        line(1, "O2", "2026-01-10T06:10:00Z", "SKU-1001", 2, "350.00"),
        line(1, "O3", "2026-01-10T06:20:00Z", "SKU-1002", 5, "100.00"),
    ]
    _, top, _ = run_report(tmp_path, orders)
    assert [(int(r["rank"]), r["sku"], int(r["units"])) for r in top] == [
        (1, "SKU-1001", 2), (2, "SKU-1003", 1), (3, "SKU-1002", 5)]


def test_summary_counts(tmp_path):
    orders = [
        line(1, "O1", "2026-01-10T06:00:00Z", "SKU-1001", 1, "100.00"),
        line(2, "O1", "2026-01-10T06:00:00Z", "SKU-1002", 2, "100.00"),
        line(1, "O2", "2026-01-12T10:00:00Z", "SKU-1003", 1, "100.00"),
        line(1, "O3", "2026-01-12T11:00:00Z", "SKU-1003", 1, "100.00", status="cancelled"),
    ]
    _, _, s = run_report(tmp_path, orders)
    assert (s["rows_read"], s["duplicate_rows"], s["lines"]) == (4, 0, 4)
    assert (s["lines_counted"], s["lines_not_counted"], s["orders"], s["units"]) == (3, 1, 2, 4)
    assert (s["first_day"], s["last_day"], s["revenue_inr"]) == ("2026-01-10", "2026-01-12", 400.0)
