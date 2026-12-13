import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import etl  # noqa: E402


def _cfg(fmt="%d.%m.%Y", fx=1.0, rename=None):
    return {"source": "unit", "fx": fx, "date_format": fmt,
            "rename": rename or {}}


def test_standardize_maps_and_converts():
    df = pd.DataFrame([
        {"kunde_id": "E1", "name": "  Lena   Weber ", "Email": "LENA@Example.DE",
         "registrierung": "15.01.2024", "betrag_eur": "100"},
    ])
    cfg = _cfg(fx=2.0, rename={"kunde_id": "customer_id", "name": "full_name",
                              "Email": "email", "registrierung": "signup_date",
                              "betrag_eur": "spend_usd"})
    out, exc = etl.standardize(df, cfg)
    assert exc == []
    row = out.iloc[0]
    assert row["full_name"] == "Lena Weber"
    assert row["email"] == "lena@example.de"
    assert row["signup_date"] == "2024-01-15"
    assert row["spend_usd"] == 200.0


def test_standardize_rejects_bad_rows():
    df = pd.DataFrame([
        {"email": "not-an-email", "signup_date": "01/01/2024", "spend_usd": "5", "customer_id": "1"},
        {"email": "ok@x.com", "signup_date": "99/99/2024", "spend_usd": "5", "customer_id": "2"},
        {"email": "ok@x.com", "signup_date": "02/30/2024", "spend_usd": "5", "customer_id": "2b"},
        {"email": "ok@x.com", "signup_date": "03/04/2024", "spend_usd": "abc", "customer_id": "3"},
    ])
    out, exc = etl.standardize(df, _cfg(fmt="%m/%d/%Y"))
    assert len(out) == 0
    assert [e["reason"].split()[0] for e in exc] == ["missing", "unparseable", "unparseable", "non-numeric"]
    assert exc[0]["row_number"] == 2


def test_merge_dedupe_keeps_earliest_signup():
    a = pd.DataFrame([{"customer_id": "A1", "full_name": "A", "email": "a@x.com",
                       "signup_date": "2024-06-01", "spend_usd": 10.0, "source_file": "us"}])
    b = pd.DataFrame([{"customer_id": "B1", "full_name": "A again", "email": "A@x.com",
                       "signup_date": "2024-01-01", "spend_usd": 20.0, "source_file": "eu"}])
    deduped, dupes = etl.merge_dedupe([a, b])
    assert len(deduped) == 1 and len(dupes) == 1
    assert deduped.iloc[0]["customer_id"] == "B1"  # earliest signup wins


def test_end_to_end_on_sample_inputs(tmp_path):
    summary = etl.main(["--indir", str(HERE / "input"), "--outdir", str(tmp_path)])
    assert summary["rows_in"] == 34
    assert summary["duplicate_emails_dropped"] == 3
    assert summary["invalid_rows_rejected"] == 7
    assert summary["rows_clean"] == summary["rows_in"] - 7 - 3

    merged = pd.read_csv(tmp_path / "merged_clean.csv")
    assert list(merged.columns) == etl.CANONICAL
    assert merged["email"].is_unique
    # no duplicates or rejected rows survived
    assert "aung.thura@" not in set(merged["email"])

    exceptions = pd.read_csv(tmp_path / "exceptions.csv")
    assert exceptions["reason"].str.contains("duplicate email").sum() == 3
    assert len(exceptions) == 10
