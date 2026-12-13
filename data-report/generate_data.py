"""Generate 10,000 rows of synthetic sales data (seeded, reproducible).

Writes input/sales_10000.csv: date, region, product, units, unit_price,
revenue. Includes a seasonal upward trend plus 40 planted revenue outliers
for the anomaly detector in report.py to find.
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REGIONS = ["NA", "EMEA", "APAC", "LATAM", "ANZ"]
PRODUCTS = {
    "widget-a": 19.99, "widget-b": 29.50, "gadget-x": 149.00,
    "gadget-y": 89.00, "sensor-k": 249.00, "cable-m": 7.99,
}


def generate(rows: int = 10_000, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    start = date(2025, 1, 1)
    day_offsets = rng.integers(0, 365, size=rows)
    dates = [start + timedelta(days=int(d)) for d in day_offsets]
    regions = rng.choice(REGIONS, size=rows)
    products = rng.choice(list(PRODUCTS), size=rows)

    day_of_year = day_offsets / 365.0
    trend = 1.0 + 0.5 * day_of_year                 # steady growth
    seasonal = 1.0 + 0.3 * np.sin(2 * np.pi * day_of_year)
    base = 20 * trend * seasonal
    units = np.maximum(1, rng.normal(base, base * 0.35).round().astype(int))

    outlier_idx = rng.choice(rows, size=40, replace=False)
    units[outlier_idx] = (units[outlier_idx] * 9).astype(int)

    prices = np.array([PRODUCTS[p] for p in products])
    revenue = (units * prices).round(2)

    return pd.DataFrame({
        "date": [d.isoformat() for d in dates],
        "region": regions,
        "product": products,
        "units": units,
        "unit_price": prices,
        "revenue": revenue,
    }).sort_values("date").reset_index(drop=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rows", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(HERE / "input" / "sales_10000.csv"))
    args = ap.parse_args(argv)

    df = generate(rows=args.rows, seed=args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"wrote {len(df)} rows -> {out}")
    return out


if __name__ == "__main__":
    main()
