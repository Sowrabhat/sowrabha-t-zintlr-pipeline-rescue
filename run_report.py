"""
Daily revenue report.

    python run_report.py sample/ --out output/

Reads orders.csv, products.csv and fx_rates.csv from the data folder and writes
daily_revenue.csv, top_products.csv and summary.json into the --out folder.
"""

import argparse

from report.build import run


def main():
    ap = argparse.ArgumentParser(description="Daily revenue report")
    ap.add_argument("data_dir", help="folder with orders.csv, products.csv and fx_rates.csv")
    ap.add_argument("--out", required=True, help="folder to write the report into")
    args = ap.parse_args()
    run(args.data_dir, args.out)


if __name__ == "__main__":
    main()
