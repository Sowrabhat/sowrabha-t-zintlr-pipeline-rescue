"""Reading the three input files."""

import os
from decimal import Decimal

import pandas as pd


def _read(data_dir, name):
    return pd.read_csv(os.path.join(data_dir, name), dtype=str, keep_default_na=False)


def load_orders(data_dir):
    return _read(data_dir, "orders.csv")


def load_products(data_dir):
    return _read(data_dir, "products.csv")


def load_fx(data_dir):
    fx = _read(data_dir, "fx_rates.csv")
    fx["rate_to_inr"] = fx["rate_to_inr"].map(Decimal)
    return fx
