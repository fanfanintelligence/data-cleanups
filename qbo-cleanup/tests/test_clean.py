import csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import clean_qbo

def test_pipeline(tmp_path):
    here = os.path.dirname(os.path.abspath(__file__))
    inp = os.path.join(here, "..", "input")
    rep = clean_qbo.main(inp, str(tmp_path))
    assert rep["input_rows"] == rep["rows_kept"] + rep["rows_removed"]
    assert rep["exact_duplicate_pairs"] >= 10
    assert rep["still_uncategorized"] < rep["transactions_categorized"]
    assert os.path.exists(tmp_path / "qbo_clean.csv")
    with open(tmp_path / "qbo_clean.csv") as f:
        rows = list(csv.DictReader(f))
    assert all(r["Category"] for r in rows)
    assert (tmp_path / "cleanup_report.json").stat().st_size > 50
