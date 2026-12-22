"""Builds the report files."""

import csv
import json
import os
from decimal import Decimal

from report.catalogue import attach_products
from report.clean import countable_lines, duplicate_rows
from report.fx import build_rate_index, rate_to_inr
from report.load import load_fx, load_orders, load_products
from report.money import line_amount_inr
from report.timeutil import report_day

TOP_N = 20


def enrich(lines, fx):
    rate_index = build_rate_index(fx)
    records = []
    for _, row in lines.iterrows():
        day = report_day(row["ordered_at"])
        rate = rate_to_inr(rate_index, row["currency"], day)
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


def daily_revenue(records):
    groups = {}
    for r in records:
        g = groups.setdefault((r["day"], r["category"]), {"orders": set(), "units": 0, "revenue": 0})
        g["orders"].add(r["order_id"])
        g["units"] += r["qty"]
        g["revenue"] += r["amount_inr"]
    rows = []
    for (day, category) in sorted(groups):
        g = groups[(day, category)]
        rows.append([day, category, len(g["orders"]), g["units"], format(g["revenue"], ".2f")])
    return rows


def top_products(records):
    totals = []
    for sku in sorted(set(r["sku"] for r in records)):
        mine = [r for r in records if r["sku"] == sku]
        revenue = sum(r["amount_inr"] for r in mine)
        totals.append((sku, len(set(r["order_id"] for r in mine)), sum(r["qty"] for r in mine), revenue))
    totals.sort(key=lambda t: (-t[3], t[0]))
    return [[i + 1, t[0], t[1], t[2], format(t[3], ".2f")] for i, t in enumerate(totals[:TOP_N])]


def summary(orders, lines, records):
    unique_lines = orders["order_line_id"].nunique()
    days = sorted(set(r["day"] for r in records))
    return {
        "rows_read": len(orders),
        "duplicate_rows": duplicate_rows(orders),
        "lines": unique_lines,
        "lines_counted": len(lines),
        "lines_not_counted": unique_lines - len(lines),
        "unknown_category_lines": sum(1 for r in records if r["category"] == "UNKNOWN"),
        "orders": len(set(r["order_id"] for r in records)),
        "units": sum(r["qty"] for r in records),
        "revenue_inr": float(round(sum(r["amount_inr"] for r in records), 2)),
        "first_day": days[0] if days else None,
        "last_day": days[-1] if days else None,
    }


def write_csv(path, header, rows):
    with open(
        path,
        "w",
        encoding="utf-8",
        newline=""
    ) as fh:

        writer = csv.writer(
            fh,
            lineterminator="\n"
        )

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
