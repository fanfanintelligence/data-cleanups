# excel-cleanup — dirty orders CSV → clean Excel + quality report

Reproducible demo of cleaning a deliberately messy order export: duplicate
rows, missing emails, mixed date formats, currency-string amounts, and
inconsistent status casing. **All data is synthetic** (AI-assisted demo, no
real customers).

## What it does

1. `make_dirty_input.py` generates `input/orders_dirty.csv` (seed=42) with
   planted defects: 12 exact duplicate rows, 8 soft duplicates (same
   `order_id`, whitespace/uppercase noise), 10 missing emails, 9 broken or
   mixed-format dates, 12 `$1,234.56`-style amounts, 10 uppercased statuses.
2. `cleanup.py` strips whitespace, lowercases email/status, parses dates
   (ISO / `MM/DD/YYYY` / unambiguous `DD/MM/YYYY`), coerces amounts to float,
   dedupes on `order_id` (keep first), and writes:
   - `output/orders_clean.xlsx` — cleaned dataset
   - `output/data_quality_report.md` — before/after counts per defect type

## Run

```bash
pip install -r requirements.txt
python3 make_dirty_input.py   # regenerate the dirty input
python3 cleanup.py            # clean + report
```

## Before / after

| metric | value |
|---|---|
| rows in (dirty) | 140 |
| rows out (deduped) | 120 |
| duplicates removed | 20 |

Exact counts for every defect type are printed as JSON on each run and
written into `output/data_quality_report.md` — rerun to reproduce.

## Tests

```bash
python3 -m pytest tests/ -q
```

Covers amount/date coercion edge cases, dedupe logic, and an end-to-end run
into a temp directory.

## Notes / assumptions

- Ambiguous slash dates (`03/05/2024`) resolve month-first; generated
  day-first dates always use day > 12 so parsing stays deterministic.
- Duplicate handling keeps the **first** occurrence per `order_id`.
