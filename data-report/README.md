# data-report — 10,000-row synthetic sales data → stats, anomalies, charts

End-to-end analytics demo: seeded data generation → summary statistics →
per-product IQR anomaly detection → matplotlib charts → markdown report.
Fully deterministic: same seed, byte-identical inputs and identical report
numbers. **All data is synthetic** (AI-assisted demo).

## Pipeline

1. `generate_data.py` (seed=7) writes `input/sales_10000.csv`:
   10,000 orders across 2025, 5 regions, 6 SKUs, with an upward trend,
   a seasonal wave, and **40 planted revenue outliers** (units × 9).
2. `report.py` reads it and writes to `output/`:
   - `stats_summary.md` — totals, monthly table, revenue by product
   - `monthly_revenue.png` — monthly revenue line
   - `revenue_by_region.png` — region bar chart
   - `anomalies_scatter.png` — every order + flagged outliers in red
   - `anomalies.csv` — the flagged rows

## Run

```bash
pip install -r requirements.txt
python3 generate_data.py   # regenerate input (optional, committed)
python3 report.py          # build report + charts
```

## Anomaly method

Per-product Tukey fences: revenue > Q3 + 3·IQR is flagged. Per-product
matters because SKUs span a ~30× price range — one global threshold would
only ever flag the expensive SKU. Detector finds the 40 planted outliers
plus a handful of natural tail rows (count printed per run).

## Tests

```bash
python3 -m pytest tests/ -q
```

Covers generator reproducibility, outlier recovery, monthly aggregation
coverage, and that a full run writes all five outputs.
