# data-cleanups

Reproducible data cleanup workflows: dirty spreadsheet/CSV exports in,
clean audit-ready datasets and reports out. Every demo is a runnable script
with seeded synthetic inputs, pytest coverage, and committed sample outputs
— rerun and you get the same numbers.

> **AI-assisted demo project.** All data is synthetic (`@example.com`
> emails, seeded generators). These are capability demos, not client
> deliverables — no real customer data was used or implied.

## Demos

| Demo | What it shows | Inputs | Outputs |
|---|---|---|---|
| [`excel-cleanup/`](excel-cleanup/) | Dedupe, date/amount coercion, whitespace & casing fixes from a messy order export → **Excel** + quality report | 140-row dirty CSV (dupes, broken dates, `$1,234.56` amounts, missing emails) | `orders_clean.xlsx` (120 rows), `data_quality_report.md` |
| [`csv-etl/`](csv-etl/) | Multi-source schema **standardization**, FX normalization, cross-file dedupe, exceptions file with per-row reasons | 3 regional CSVs, 3 different date formats & currencies | `merged_clean.csv` (24 rows), `exceptions.csv` (10 rows) |
| [`data-report/`](data-report/) | Statistics, per-product **IQR anomaly detection**, matplotlib charts over 10,000 rows | seeded 10,000-row sales CSV (40 planted outliers) | `stats_summary.md`, 3 PNG charts, `anomalies.csv` (38 flagged) |

## Quickstart

```bash
pip install -r requirements.txt
./run_all.sh        # regenerate inputs, run all three demos, run all tests
# or: make all
```

Run a single demo, e.g.:

```bash
cd excel-cleanup && python3 make_dirty_input.py && python3 cleanup.py
python3 -m pytest excel-cleanup/tests -q
```

## Verified sample-run numbers (Python 3.9, pandas 2.3)

- excel-cleanup: **140 rows in → 120 out**, 20 duplicates removed, every
  defect class counted in the report.
- csv-etl: **34 rows in → 24 clean**, 7 invalid rejected with reasons,
  3 duplicate emails dropped (counts add up exactly).
- data-report: **10,000 rows**, $23.4M synthetic revenue, 38 outliers
  flagged by the per-product fence (40 planted + natural tail).

All 12 pytest tests pass on a clean run (`./run_all.sh` runs them for you).

## Design notes

- **Nothing is dropped silently** — every rejected/deduped row lands in an
  exceptions file or a metric in the quality report.
- **Deterministic** — seeded generators and fixed sort keys; charts and
  reports rebuild identically.
- **Documented assumptions** — e.g. ambiguous slash dates resolve
  month-first, FX rates are fixed synthetic constants. Each demo README
  lists its rules.

## Requirements

Python 3.9+, `pandas`, `numpy`, `matplotlib`, `openpyxl`, `pytest`
(see per-demo `requirements.txt`).
