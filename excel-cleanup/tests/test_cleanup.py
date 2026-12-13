import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import cleanup  # noqa: E402


def test_parse_amount_currency_and_garbage():
    assert cleanup.parse_amount("$1,234.56") == 1234.56
    assert cleanup.parse_amount("42") == 42.0
    assert pd.isna(cleanup.parse_amount("abc"))


def test_parse_date_formats():
    assert cleanup.parse_date("2024-03-05") == pd.Timestamp("2024-03-05")
    assert cleanup.parse_date("03/05/2024") == pd.Timestamp("2024-03-05")  # month-first
    assert cleanup.parse_date("25/03/2024") == pd.Timestamp("2024-03-25")  # day-first
    assert pd.isna(cleanup.parse_date("not-a-date"))


def test_clean_dedupes_and_normalizes():
    df = pd.DataFrame({
        "order_id": ["ORD-1", "ORD-1", "ORD-2"],
        "customer": [" Alice  ", "Alice", "Bob"],
        "email": ["A@Example.com", "a@example.com", ""],
        "order_date": ["2024-01-05", "2024-01-05", "01/02/2024"],
        "amount": ["$1,000.50", "$1,000.50", "10"],
        "quantity": ["2", "2", "x"],
        "status": ["SHIPPED", "shipped", "bogus"],
    })
    out, stats = cleanup.clean(df)
    assert stats["rows_in"] == 3
    assert stats["rows_out"] == 2
    assert stats["duplicates_removed"] == 1
    assert list(out["amount_usd"]) == [1000.5, 10.0]  # sorted by order_id
    assert set(out["status"]) <= {"shipped", "bogus"}
    assert stats["invalid_statuses"] == 1
    assert stats["missing_emails"] == 1


def test_end_to_end(tmp_path):
    inp = tmp_path / "dirty.csv"
    inp.write_text(
        "order_id,customer,email,order_date,amount,quantity,status\n"
        "ORD-1,Alice,a@x.com,2024-02-01,$5.00,1,pending\n"
        "ORD-1,Alice,a@x.com,2024-02-01,$5.00,1,pending\n"
    )
    stats = cleanup.main(["--input", str(inp), "--outdir", str(tmp_path / "out")])
    assert stats["rows_in"] == 2 and stats["rows_out"] == 1
    assert (tmp_path / "out" / "orders_clean.xlsx").exists()
    report = (tmp_path / "out" / "data_quality_report.md").read_text()
    assert "Duplicate rows removed | 1" in report
