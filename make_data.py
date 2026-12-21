"""
Makes a data folder of any size (orders.csv, products.csv, fx_rates.csv), so you can test with a big one.
Same --seed gives the same files.

    python make_data.py big/ --lines 1000000
    python make_data.py other/ --lines 200000 --seed 7

The number of order lines is approximate. Do not commit the files you generate.
"""

import argparse
import csv
import os
import random
import time
from datetime import date, datetime, timedelta, timezone

UTC = timezone.utc
CATEGORIES = ["Beauty", "Books", "Electronics", "Fashion", "Home", "Kitchen", "Sports", "Toys"]
ADJ = ["Classic", "Smart", "Mini", "Ultra", "Eco", "Pro", "Daily", "Cosy", "Urban", "Royal", "Swift", "Prime"]
NOUN = {
    "Beauty": ["Face Wash", "Serum", "Lip Balm", "Hair Oil", "Sunscreen"],
    "Books": ["Novel", "Cookbook", "Atlas", "Workbook", "Comic"],
    "Electronics": ["Earbuds", "Charger", "Speaker", "Smartwatch", "Power Bank"],
    "Fashion": ["Kurta", "Sneakers", "Backpack", "Jacket", "Saree"],
    "Home": ["Lamp", "Cushion", "Curtain", "Bedsheet", "Clock"],
    "Kitchen": ["Kettle", "Pressure Cooker", "Mixer", "Tawa", "Lunch Box"],
    "Sports": ["Yoga Mat", "Cricket Bat", "Football", "Dumbbell", "Racket"],
    "Toys": ["Puzzle", "Robot", "Doll", "Blocks", "Board Game"],
}
CURRENCIES = ["INR", "USD", "EUR", "GBP", "AED"]
CURRENCY_WEIGHTS = [0.60, 0.18, 0.09, 0.07, 0.06]
FX_START = {"USD": 84.60, "EUR": 98.40, "GBP": 112.30}
WINDOW_START = datetime(2025, 12, 31, 18, 30, tzinfo=UTC)
WINDOW_END = datetime(2026, 3, 31, 18, 30, tzinfo=UTC)
FX_FIRST, FX_LAST = date(2025, 12, 1), date(2026, 4, 2)
HOLIDAYS = {date(2025, 12, 25), date(2026, 1, 1), date(2026, 1, 26), date(2026, 3, 4), date(2026, 3, 20)}
N_SKUS = 300


def ts(epoch):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def epoch(dt):
    return int(dt.timestamp())


def make_fx(rng):
    """Daily rates to INR on working days; weekends, holidays and a few random days are missing."""
    rows, level = [], dict(FX_START)
    d = FX_FIRST
    skip_one = {(rng.choice(["USD", "EUR", "GBP", "AED"]), FX_FIRST + timedelta(days=rng.randrange(35, 115)))
                for _ in range(4)}
    while d <= FX_LAST:
        if d.weekday() < 5 and d not in HOLIDAYS:
            for c in ("USD", "EUR", "GBP"):
                level[c] *= 1 + rng.gauss(0.0006, 0.0015)
            day_rates = {"USD": level["USD"], "EUR": level["EUR"], "GBP": level["GBP"],
                         "AED": level["USD"] / 3.6725 * (1 + rng.gauss(0, 0.0004))}
            for c in ("USD", "EUR", "GBP", "AED"):
                if (c, d) not in skip_one:
                    rows.append((d.isoformat(), c, "%.4f" % day_rates[c]))
        d += timedelta(days=1)
    return rows


def make_catalogue(rng):
    """Every SKU has one or more versions (valid_from = from when that name / category applies)."""
    w0, w1 = epoch(WINDOW_START), epoch(WINDOW_END)
    old0, old1 = epoch(datetime(2024, 6, 1, tzinfo=UTC)), epoch(datetime(2025, 11, 30, tzinfo=UTC))
    numbers = rng.sample(range(1000, 9000), N_SKUS + 3)
    skus = []
    for i in range(N_SKUS):
        cat = rng.choice(CATEGORIES)
        name = "%s %s" % (rng.choice(ADJ), rng.choice(NOUN[cat]))
        sku = {"sku": "SKU-%d" % numbers[i], "base_inr": round(10 ** rng.uniform(2.3, 4.5), 2),
               "weight": 1.0 / (i + 4) ** 0.9, "versions": []}
        if i % 50 == 7:  # launched in the catalogue during the period, but pre-orders came in earlier
            first = rng.randrange(epoch(datetime(2026, 2, 1, tzinfo=UTC)), epoch(datetime(2026, 3, 10, tzinfo=UTC)))
            sku["weight"] = 0.004
        else:
            first = rng.randrange(old0, old1)
        sku["versions"].append((first, name, cat))
        late = i % 50 == 7
        if not late and i >= 60 and rng.random() < 0.12:  # changed during the period, sometimes twice
            t = rng.randrange(w0 + 86400 * 5, w1 - 86400 * 30)
            for n in range(2 if rng.random() < 0.3 else 1):
                if n:
                    t = rng.randrange(t + 86400 * 3, w1 - 86400 * 2)
                prev_name, prev_cat = sku["versions"][-1][1], sku["versions"][-1][2]
                if rng.random() < 0.65:
                    new_cat = rng.choice([c for c in CATEGORIES if c != prev_cat])
                    new_name = "%s %s" % (prev_name.split()[0], rng.choice(NOUN[new_cat]))
                else:
                    new_cat, new_name = prev_cat, "%s %s" % (rng.choice(ADJ), " ".join(prev_name.split()[1:]))
                sku["versions"].append((t, new_name, new_cat))
        if i >= 60 and rng.random() < 0.03:  # already announced for after the period
            fut = epoch(datetime(2026, 4, 15, tzinfo=UTC)) + rng.randrange(0, 86400 * 10)
            last = sku["versions"][-1]
            sku["versions"].append((fut, last[1] + " v2", rng.choice([c for c in CATEGORIES if c != last[2]])))
        skus.append(sku)
    ghosts = [{"sku": "SKU-%d" % numbers[N_SKUS + j], "base_inr": round(10 ** rng.uniform(2.5, 3.5), 2),
               "weight": 0.003, "versions": []} for j in range(3)]  # sold, but missing from the catalogue
    return skus, ghosts


def price(rng, sku, currency):
    inr = sku["base_inr"] * rng.uniform(0.96, 1.04)
    if currency == "INR":
        return "%.2f" % (int(inr) + rng.choice([0.0, 0.0, 0.5, 0.99, 0.49, 0.25]))
    approx = {"USD": 85.0, "EUR": 99.0, "GBP": 113.0, "AED": 23.1}[currency]
    return "%.2f" % (inr / approx)


def follow_ups(rng, status, qty):
    """Later re-sends of a line: list of (delay_seconds, status, qty)."""
    h = 3600
    if status == "payment_pending":
        return [(rng.randrange(h // 10, 48 * h), "paid", qty)] if rng.random() < 0.6 else []
    if status != "paid":
        return []
    r = rng.random()
    if r < 0.015:
        return [(rng.randrange(30, 6 * h), "paid", qty)]                          # sent again, unchanged
    if r < 0.025:
        return [(rng.randrange(h, 72 * h), "shipped", qty)]
    if r < 0.032:
        d = rng.randrange(h, 72 * h)
        return [(d, "shipped", qty), (d + rng.randrange(24 * h, 120 * h), "delivered", qty)]
    if r < 0.044:
        d = rng.randrange(h, 72 * h)
        out = [(d, "shipped", qty)] if rng.random() < 0.5 else []
        return out + [(d + rng.randrange(24 * h, 400 * h), "refunded", qty)]
    if r < 0.049:
        return [(rng.randrange(h // 10, 24 * h), "cancelled", qty)]
    if r < 0.055:
        return [(rng.randrange(h // 10, 12 * h), "paid", qty - 1 if qty > 1 else qty + 1)]  # quantity corrected
    return []


def generate(out, lines=12000, seed=1):
    rng = random.Random(seed)
    os.makedirs(out, exist_ok=True)
    fx_rows = make_fx(rng)
    skus, ghosts = make_catalogue(rng)
    sellable = skus + ghosts
    weights = [s["weight"] for s in sellable]

    products = [(s["sku"], ts(v[0]), v[1], v[2]) for s in skus for v in s["versions"]]
    rng.shuffle(products)
    with open(os.path.join(out, "products.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sku", "valid_from", "product_name", "category"])
        w.writerows(products)
    with open(os.path.join(out, "fx_rates.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "currency", "rate_to_inr"])
        w.writerows(fx_rows)

    w0, w1 = epoch(WINDOW_START), epoch(WINDOW_END)
    n_orders = max(int(lines / (1.85 * 1.08)), 10)
    times = sorted(rng.randrange(w0, w1) for _ in range(n_orders))
    planned = []  # (ordered_at, [sku, ...] or None)
    for t in times:
        planned.append((t, None))
    for _ in range(6):  # orders one second before and exactly at midnight India time
        day = WINDOW_START + timedelta(days=rng.randrange(1, 89))
        planned.append((epoch(day) - 1, None))
        planned.append((epoch(day), None))
    for s in skus:  # orders exactly when a new version starts, and one second before
        for v in s["versions"]:
            if w0 < v[0] < w1:
                planned.append((v[0] - 1, [s]))
                planned.append((v[0], [s]))
    planned.sort(key=lambda p: p[0])

    rows = []  # (send_time, seq, row)
    seq = 0
    first_order = rng.randrange(1000000, 5000000)
    for i, (t, forced) in enumerate(planned):
        order_id = "O%d" % (first_order + i)
        currency = rng.choices(CURRENCIES, CURRENCY_WEIGHTS)[0]
        if forced:
            items = forced
        else:
            k = rng.choices([1, 2, 3, 4], [0.5, 0.25, 0.15, 0.10])[0]
            items = rng.choices(sellable, weights, k=k)
            if k >= 2 and rng.random() < 0.015:
                items[1] = items[0]  # same product twice in one order: two separate lines
        when = ts(t)
        for n, sku in enumerate(items, 1):
            qty = rng.choices([1, 2, 3, 4, 5, 6], [70, 18, 7, 2, 2, 1])[0]
            r = rng.random()
            status = ("payment_pending" if r < 0.04 else "cancelled" if r < 0.06 else
                      "refunded" if r < 0.07 else "paid")
            line = ["%s-%d" % (order_id, n), order_id, when, sku["sku"], qty, price(rng, sku, currency), currency]
            rows.append((t, seq, line + [status]))
            seq += 1
            for delay, st, q in follow_ups(rng, status, qty):
                again = list(line)
                again[4] = q
                rows.append((t + delay, seq, again + [st]))
                seq += 1
    rows.sort(key=lambda r: (r[0], r[1]))

    with open(os.path.join(out, "orders.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["order_line_id", "order_id", "ordered_at", "sku", "qty", "unit_price", "currency", "status"])
        for r in rows:
            w.writerow(r[2])
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", help="folder to write orders.csv, products.csv and fx_rates.csv into")
    ap.add_argument("--lines", type=int, default=1000000)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    n = generate(a.out, a.lines, a.seed)
    print("wrote %d order lines to %s" % (n, os.path.join(a.out, "orders.csv")))


if __name__ == "__main__":
    main()
