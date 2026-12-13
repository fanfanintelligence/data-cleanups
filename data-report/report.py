"""Data report demo: stats + IQR anomaly detection + charts for sales data.

Reads input/sales_10000.csv (generate with generate_data.py) and writes to
output/: stats_summary.md, monthly_revenue.png, revenue_by_region.png,
anomalies_scatter.png. Deterministic — same input, same report.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent


def load(path):
    df = pd.read_csv(path, parse_dates=["date"])
    return df


def detect_anomalies(df: pd.DataFrame, k: float = 3.0):
    """Flag revenue > k IQR above Q3 (per product, since SKUs differ 30x)."""
    flagged = []
    for _, grp in df.groupby("product"):
        q1, q3 = grp["revenue"].quantile([0.25, 0.75])
        upper = q3 + k * (q3 - q1)
        flagged.append(grp[grp["revenue"] > upper])
    out = pd.concat(flagged) if flagged else df.iloc[0:0]
    return out


def monthly_revenue(df: pd.DataFrame) -> pd.Series:
    return df.set_index("date")["revenue"].resample("ME").sum().round(2)


def make_charts(df, monthly, anomalies, outdir: Path):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    monthly.plot(ax=ax, color="#1f77b4")
    ax.set_title("Monthly revenue (synthetic 2025)")
    ax.set_ylabel("USD")
    ax.grid(alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(outdir / "monthly_revenue.png", dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    df.groupby("region")["revenue"].sum().sort_values().plot.bar(ax=ax, color="#ff7f0e")
    ax.set_title("Total revenue by region")
    ax.set_ylabel("USD")
    fig.tight_layout()
    fig.savefig(outdir / "revenue_by_region.png", dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.scatter(df["date"], df["revenue"], s=6, alpha=0.35, label="orders")
    ax.scatter(anomalies["date"], anomalies["revenue"], s=28, color="red",
               label=f"anomalies (n={len(anomalies)})")
    ax.set_title("Revenue per order with IQR outliers highlighted")
    ax.set_ylabel("USD")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(outdir / "anomalies_scatter.png", dpi=120)
    plt.close(fig)


def build_summary(df, monthly, anomalies) -> str:
    top_products = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
    lines = [
        "# Sales Data Report (synthetic demo)",
        "",
        f"- Rows: **{len(df)}** | Date range: {df['date'].min().date()} → {df['date'].max().date()}",
        f"- Total revenue: **${df['revenue'].sum():,.2f}**",
        f"- Revenue mean / median: ${df['revenue'].mean():,.2f} / ${df['revenue'].median():,.2f}",
        f"- Units sold: {df['units'].sum():,}",
        f"- Anomalies flagged (per-product revenue > Q3 + 3·IQR): **{len(anomalies)}**",
        "",
        "## Monthly revenue",
        "",
        "| month | revenue (USD) |",
        "|---|---|",
    ]
    for ts, val in monthly.items():
        lines.append(f"| {ts.strftime('%Y-%m')} | {val:,.2f} |")
    lines += ["", "## Revenue by product", "", "| product | revenue (USD) |", "|---|---|"]
    for p, v in top_products.items():
        lines.append(f"| {p} | {v:,.2f} |")
    lines += [
        "",
        "## Charts",
        "",
        "- `monthly_revenue.png`",
        "- `revenue_by_region.png`",
        "- `anomalies_scatter.png`",
        "",
        "_Synthetic dataset, seeded generator — rerun produces identical output._",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(HERE / "input" / "sales_10000.csv"))
    ap.add_argument("--outdir", default=str(HERE / "output"))
    args = ap.parse_args(argv)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    df = load(args.input)
    anomalies = detect_anomalies(df)
    monthly = monthly_revenue(df)

    make_charts(df, monthly, anomalies, outdir)
    (outdir / "stats_summary.md").write_text(build_summary(df, monthly, anomalies))
    anomalies.to_csv(outdir / "anomalies.csv", index=False)

    print(json.dumps({
        "rows": len(df),
        "total_revenue": round(float(df["revenue"].sum()), 2),
        "anomalies": len(anomalies),
        "outputs": ["stats_summary.md", "monthly_revenue.png",
                    "revenue_by_region.png", "anomalies_scatter.png", "anomalies.csv"],
    }, indent=2))
    return df, anomalies


if __name__ == "__main__":
    main()
