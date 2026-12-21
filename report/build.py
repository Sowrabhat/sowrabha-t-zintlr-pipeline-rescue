"""Builds the report files."""

import csv
import json
import os
from decimal import Decimal
from collections import defaultdict
from dataclasses import dataclass, field

from report.catalogue import attach_products
from report.clean import countable_lines, duplicate_rows
from report.fx import rate_lookup
from report.load import load_fx, load_orders, load_products
from report.money import line_amount_inr
from report.timeutil import report_day

TOP_N = 20


def enrich(lines, fx):
    rate_to_inr = rate_lookup(fx)
    records = []
    for _, row in lines.iterrows():
        day = report_day(row["ordered_at"])
        rate = rate_to_inr(row["currency"], day)
        qty = int(row["qty"])
        records.append({
            "order_line_id": row["order_line_id"],
            "order_id": row["order_id"],
            "day": day,
            "sku": row["sku"],
            "category": row["category"],
            "qty": qty,
            "amount_inr": line_amount_inr(qty, Decimal(row["unit_price"]), rate),
        })
    return records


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


def daily_revenue(records):
    groups = defaultdict(Totals)
    for r in records:
        groups[r["day"], r["category"]].add(r["order_id"], r["qty"], r["amount_inr"])
    return [[day, category, *group.values()] for (day, category), group in sorted(groups.items())]


def top_products(records):
    groups = defaultdict(Totals)
    for r in records:
        groups[r["sku"]].add(r["order_id"], r["qty"], r["amount_inr"])
    ranked = sorted(groups, key=lambda sku: (-groups[sku].revenue, sku))
    return [[rank, sku, *groups[sku].values()] for rank, sku in enumerate(ranked[:TOP_N], 1)]


def summary(orders, lines, records):
    days = sorted(set(r["day"] for r in records))
    return {
        "rows_read": len(orders),
        "duplicate_rows": duplicate_rows(orders),
        "lines": orders["order_line_id"].nunique(),
        "lines_counted": len(records),
        "lines_not_counted": orders["order_line_id"].nunique() - len(lines),
        "unknown_category_lines": sum(1 for r in records if r["category"] == "UNKNOWN"),
        "orders": len(set(r["order_id"] for r in records)),
        "units": sum(r["qty"] for r in records),
        "revenue_inr": float(round(sum(r["amount_inr"] for r in records), 2)),
        "first_day": days[0] if days else None,
        "last_day": days[-1] if days else None,
    }


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(data_dir, out_dir):
    orders = load_orders(data_dir)
    products = load_products(data_dir)
    fx = load_fx(data_dir)

    lines = countable_lines(orders)
    with_products = attach_products(lines, products)
    records = enrich(with_products, fx)

    os.makedirs(out_dir, exist_ok=True)
    write_csv(os.path.join(out_dir, "daily_revenue.csv"), ["day", "category", "orders", "units", "revenue_inr"],
              daily_revenue(records))
    write_csv(os.path.join(out_dir, "top_products.csv"), ["rank", "sku", "orders", "units", "revenue_inr"],
              top_products(records))
    with open(os.path.join(out_dir, "summary.json"), "w") as fh:
        json.dump(summary(orders, lines, records), fh, indent=2)
    print("report written to %s (%d lines)" % (out_dir, len(records)))
