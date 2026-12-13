"""Excel cleanup demo: read a dirty orders CSV, write a clean XLSX + quality report.

Synthetic demo data. Usage:
    python3 cleanup.py [--input input/orders_dirty.csv] [--outdir output]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
VALID_STATUSES = {"pending", "shipped", "delivered", "cancelled"}


def parse_amount(raw):
    """Coerce '$1,234.50'-style strings to float; NaN when unparseable."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return float("nan")
    if isinstance(raw, (int, float)):
        return float(raw)
    s = re.sub(r"[^0-9.+-]", "", str(raw))
    try:
        return float(s)
    except ValueError:
        return float("nan")


def parse_date(raw):
    """Parse ISO or slash dates.

    Order tried: %Y-%m-%d, %m/%d/%Y, %d/%m/%Y. Ambiguous slash dates like
    03/05/2024 resolve month-first (documented demo convention).
    """
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return pd.NaT
    s = str(raw).strip()
    if not s:
        return pd.NaT
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
        ts = pd.to_datetime(s, format=fmt, errors="coerce")
        if pd.notna(ts):
            return ts
    return pd.NaT


def clean(df: pd.DataFrame):
    """Return (clean_df, stats). Pure function so tests can drive it directly."""
    stats = {"rows_in": len(df)}
    df = df.copy()
    for col in df.columns:
        df[col] = df[col].astype("string").str.strip()
    df["email"] = df["email"].str.lower()
    df["status"] = df["status"].str.lower()

    stats["missing_emails"] = int((df["email"].isna() | (df["email"] == "")).sum())
    stats["invalid_statuses"] = int((~df["status"].isin(VALID_STATUSES)).sum())
    df["order_date_clean"] = df["order_date"].map(parse_date)
    stats["unparseable_dates"] = int(df["order_date_clean"].isna().sum())
    df["amount_usd"] = df["amount"].map(parse_amount)
    stats["unparseable_amounts"] = int(df["amount_usd"].isna().sum())

    before = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    stats["duplicates_removed"] = before - len(df)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("Int64")

    out = df.sort_values("order_id").reset_index(drop=True)
    stats["rows_out"] = len(out)
    stats["status_counts"] = out["status"].fillna("(blank)").value_counts().to_dict()
    return out, stats


def build_report(stats: dict, df: pd.DataFrame) -> str:
    dates = df["order_date_clean"].dropna()
    lines = [
        "# Data Quality Report — orders_dirty.csv",
        "",
        "Synthetic demo dataset (AI-assisted). No real customer data.",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Rows in (dirty) | {stats['rows_in']} |",
        f"| Rows out (clean, deduped by order_id) | {stats['rows_out']} |",
        f"| Duplicate rows removed | {stats['duplicates_removed']} |",
        f"| Missing emails | {stats['missing_emails']} |",
        f"| Unparseable dates | {stats['unparseable_dates']} |",
        f"| Unparseable amounts | {stats['unparseable_amounts']} |",
        f"| Invalid statuses | {stats['invalid_statuses']} |",
        "",
        "## Cleaned date range",
        "",
        f"- {dates.min().date()} → {dates.max().date()} ({len(dates)} parseable dates)",
        "",
        "## Status distribution (after cleanup)",
        "",
        "| status | count |",
        "|---|---|",
    ]
    for k, v in sorted(stats["status_counts"].items()):
        lines.append(f"| {k} | {v} |")
    lines += [
        "",
        "## Rules applied",
        "",
        "- Strip whitespace; lowercase `email` and `status`.",
        "- Deduplicate on `order_id`, keeping the first occurrence.",
        "- Dates: accept ISO / US slash / day-first slash (day > 12 disambiguates).",
        "- Amounts: strip currency symbols and thousands separators → float.",
        "- Quantity coerced to nullable integer.",
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", default=str(HERE / "input" / "orders_dirty.csv"))
    ap.add_argument("--outdir", default=str(HERE / "output"))
    args = ap.parse_args(argv)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    cleaned, stats = clean(df)
    xlsx = outdir / "orders_clean.xlsx"
    cleaned.to_excel(xlsx, index=False, sheet_name="orders_clean", engine="openpyxl")
    (outdir / "data_quality_report.md").write_text(build_report(stats, cleaned))
    stats["output_xlsx"] = str(xlsx)
    print(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    main()
