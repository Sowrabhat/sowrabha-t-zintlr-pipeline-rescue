"""Aggregate eligible lines and write the two reports and their reconciliation."""

import csv
import json
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from report.catalogue import attach_products
from report.clean import countable_lines, duplicate_rows
from report.fx import rate_lookup
from report.load import load_fx, load_orders, load_products
from report.money import line_amount_inr
from report.timeutil import report_days

TOP_N = 20


@dataclass
class Totals:
    orders: set = field(default_factory=set)
    units: int = 0
    revenue: Decimal = Decimal(0)

    def add(self, order_id, qty, amount):
        self.orders.add(order_id)
        self.units += qty
        self.revenue += amount

    def values(self):
        return len(self.orders), self.units, f"{self.revenue:.2f}"


def aggregate(lines, fx):
    rate = rate_lookup(fx)
    daily = defaultdict(Totals)
    products = defaultdict(Totals)
    overall = Totals()
    days = report_days(lines["order_time"])
    columns = ["order_id", "sku", "category", "currency", "qty", "unit_price"]
    rows = lines[columns].itertuples(index=False, name=None)
    for date, (order, sku, category, currency, quantity, price) in zip(days, rows):
        day = date.isoformat()
        qty = int(quantity)
        amount = line_amount_inr(qty, Decimal(price), rate(currency, day))
        daily[day, category].add(order, qty, amount)
        products[sku].add(order, qty, amount)
        overall.add(order, qty, amount)
    return daily, products, overall


def daily_revenue(groups):
    return [[day, category, *group.values()] for (day, category), group in sorted(groups.items())]


def top_products(groups):
    ranked = sorted(groups, key=lambda sku: (-groups[sku].revenue, sku))
    return [[rank, sku, *groups[sku].values()] for rank, sku in enumerate(ranked[:TOP_N], 1)]


def summary(orders, counted, daily_rows, overall):
    duplicates = duplicate_rows(orders)
    distinct = len(orders) - duplicates
    return {
        "rows_read": len(orders),
        "duplicate_rows": duplicates,
        "lines": distinct,
        "lines_counted": len(counted),
        "lines_not_counted": distinct - len(counted),
        "unknown_category_lines": int((counted["category"] == "UNKNOWN").sum()),
        "orders": len(overall.orders),
        "units": overall.units,
        "revenue_inr": float(round(overall.revenue, 2)),
        "first_day": daily_rows[0][0] if daily_rows else None,
        "last_day": daily_rows[-1][0] if daily_rows else None,
    }


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(data_dir, out_dir):
    orders = load_orders(data_dir)
    lines = attach_products(countable_lines(orders), load_products(data_dir))
    daily, products, overall = aggregate(lines, load_fx(data_dir))
    rows = daily_revenue(daily)
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "daily_revenue.csv",
              ["day", "category", "orders", "units", "revenue_inr"], rows)
    write_csv(output / "top_products.csv",
              ["rank", "sku", "orders", "units", "revenue_inr"], top_products(products))
    with (output / "summary.json").open("w", encoding="utf-8") as fh:
        json.dump(summary(orders, lines, rows, overall), fh, indent=2)
    print(f"report written to {out_dir} ({len(lines)} lines)")
