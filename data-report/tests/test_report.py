import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import generate_data  # noqa: E402
import report  # noqa: E402


@pytest.fixture(scope="module")
def sales_df():
    return generate_data.generate(rows=10_000, seed=7)


def test_generate_is_reproducible(sales_df):
    again = generate_data.generate(rows=10_000, seed=7)
    assert sales_df.equals(again)
    assert len(sales_df) == 10_000
    assert (sales_df["revenue"] > 0).all()
    assert sorted(sales_df["region"].unique()) == ["ANZ", "APAC", "EMEA", "LATAM", "NA"]


def test_detect_anomalies_finds_planted_outliers(sales_df):
    anomalies = report.detect_anomalies(sales_df)
    # 40 planted outliers (units x 9); expect nearly all flagged
    assert 35 <= len(anomalies) <= 60
    # every flagged row must exceed its own product's Q3 + 3*IQR fence
    for _, row in anomalies.iterrows():
        grp = sales_df[sales_df["product"] == row["product"]]["revenue"]
        q1, q3 = grp.quantile([0.25, 0.75])
        assert row["revenue"] > q3 + 3.0 * (q3 - q1)


def test_monthly_revenue_covers_2025(sales_df):
    df = sales_df.assign(date=pd.to_datetime(sales_df["date"]))
    monthly = report.monthly_revenue(df)
    assert len(monthly) == 12
    assert monthly.sum() > 0


def test_end_to_end_writes_all_outputs(tmp_path, sales_df):
    inp = tmp_path / "sales.csv"
    sales_df.to_csv(inp, index=False)
    report.main(["--input", str(inp), "--outdir", str(tmp_path / "out")])
    for name in ["stats_summary.md", "monthly_revenue.png",
                 "revenue_by_region.png", "anomalies_scatter.png", "anomalies.csv"]:
        assert (tmp_path / "out" / name).exists(), name
    summary = (tmp_path / "out" / "stats_summary.md").read_text()
    assert "Rows: **10000**" in summary
