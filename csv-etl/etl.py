"""CSV ETL demo: standardize, merge, dedupe multi-source customer CSVs.

Three regional exports use different column names, date formats and
currencies. This script maps them onto one canonical schema, converts spend
to USD, dedupes across files by email (keep earliest signup) and writes any
rejected rows to an exceptions file with reasons.

Synthetic demo data. Usage:
    python3 etl.py [--indir input] [--outdir output]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")

# Fixed synthetic FX rates (demo convention, not live market data).
FILES = [
    {
        "path": "customers_us.csv", "source": "us", "fx": 1.0,
        "date_format": "%m/%d/%Y",
        "rename": {"id": "customer_id", "name": "full_name", "email": "email",
                   "signup_date": "signup_date", "total_spent_usd": "spend_usd"},
    },
    {
        "path": "customers_eu.csv", "source": "eu", "fx": 1.08,
        "date_format": "%d.%m.%Y",
        "rename": {"kunde_id": "customer_id", "name": "full_name", "Email": "email",
                   "registrierung": "signup_date", "betrag_eur": "spend_usd"},
    },
    {
        "path": "customers_apac.csv", "source": "apac", "fx": 0.0068,
        "date_format": "%Y-%m-%d",
        "rename": {"member_no": "customer_id", "full_name": "full_name",
                   "email": "email", "joined": "signup_date", "paid_jpy": "spend_usd"},
    },
]

CANONICAL = ["customer_id", "full_name", "email", "signup_date", "spend_usd", "source_file"]


def _clean_name(raw):
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return ""
    return re.sub(r"\s+", " ", str(raw)).strip()


def standardize(df: pd.DataFrame, config: dict):
    """Map one source file onto the canonical schema.

    Returns (clean_df, exceptions) where exceptions is a list of dicts with
    source_file / row_number / reason / raw.
    """
    df = df.rename(columns=config["rename"])
    source = config["source"]
    clean_rows, exceptions = [], []

    for idx, row in df.iterrows():
        row_number = idx + 2  # 1-based incl. header
        raw = row.to_dict()

        def reject(reason):
            exceptions.append({"source_file": source, "row_number": row_number,
                               "reason": reason, "raw": json.dumps(raw, default=str)})

        email = str(raw.get("email", "") or "").strip().lower()
        if not email or not EMAIL_RE.match(email):
            reject("missing or invalid email")
            continue

        signup = pd.to_datetime(str(raw.get("signup_date", "")).strip(),
                                format=config["date_format"], errors="coerce")
        if pd.isna(signup):
            reject(f"unparseable signup_date (expected {config['date_format']})")
            continue

        spend = pd.to_numeric(raw.get("spend_usd"), errors="coerce")
        if pd.isna(spend):
            reject("non-numeric spend")
            continue

        clean_rows.append({
            "customer_id": str(raw.get("customer_id", "")).strip(),
            "full_name": _clean_name(raw.get("full_name", "")),
            "email": email,
            "signup_date": signup.strftime("%Y-%m-%d"),
            "spend_usd": round(float(spend) * config["fx"], 2),
            "source_file": source,
        })

    return pd.DataFrame(clean_rows, columns=CANONICAL), exceptions


def merge_dedupe(frames):
    """Concatenate, then dedupe by email (case-insensitive) keeping the earliest signup."""
    merged = pd.concat(frames, ignore_index=True)
    merged["_signup_dt"] = pd.to_datetime(merged["signup_date"])
    merged["_email_key"] = merged["email"].astype("string").str.lower().str.strip()
    merged = merged.sort_values(["_email_key", "_signup_dt", "source_file"]).reset_index(drop=True)
    dupes = merged[merged.duplicated(subset=["_email_key"], keep="first")]
    deduped = merged[~merged.duplicated(subset=["_email_key"], keep="first")]
    deduped = deduped.drop(columns=["_signup_dt", "_email_key"])
    dupes = dupes.drop(columns=["_signup_dt"])
    return deduped, dupes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--indir", default=str(HERE / "input"))
    ap.add_argument("--outdir", default=str(HERE / "output"))
    args = ap.parse_args(argv)

    indir, outdir = Path(args.indir), Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    frames, all_exceptions, rows_in = [], [], 0
    for cfg in FILES:
        df = pd.read_csv(indir / cfg["path"], dtype=str, keep_default_na=False)
        rows_in += len(df)
        clean_df, exceptions = standardize(df, cfg)
        frames.append(clean_df)
        all_exceptions.extend(exceptions)

    deduped, dupes = merge_dedupe(frames)
    for _, d in dupes.iterrows():
        all_exceptions.append({
            "source_file": d["source_file"], "row_number": "",
            "reason": "duplicate email (kept earliest signup)",
            "raw": json.dumps({k: d[k] for k in CANONICAL}, default=str),
        })

    merged_path = outdir / "merged_clean.csv"
    exc_path = outdir / "exceptions.csv"
    deduped.to_csv(merged_path, index=False)
    pd.DataFrame(all_exceptions, columns=["source_file", "row_number", "reason", "raw"]
                 ).to_csv(exc_path, index=False)

    summary = {
        "rows_in": rows_in,
        "rows_clean": len(deduped),
        "duplicate_emails_dropped": len(dupes),
        "invalid_rows_rejected": len(all_exceptions) - len(dupes),
        "merged_csv": str(merged_path),
        "exceptions_csv": str(exc_path),
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
