# csv-etl — multi-source customer CSVs → one canonical schema

Merges three regional exports (US / EU / APAC) that disagree on column
names, date formats and currency into a single canonical dataset, with every
rejected row captured for review. **All data is synthetic** (AI-assisted
demo, no real customers).

## Inputs (deliberately messy)

| file | columns | date format | currency | planted defects |
|---|---|---|---|---|
| `customers_us.csv` | `id,name,email,signup_date,total_spent_usd` | `MM/DD/YYYY` | USD | bad email, impossible date, `n/a` amount, dup email |
| `customers_eu.csv` | `kunde_id,name,Email,registrierung,betrag_eur` | `DD.MM.YYYY` | EUR | empty email, `31.02.2024`, `vierzig`, dup email |
| `customers_apac.csv` | `member_no,full_name,email,joined,paid_jpy` | `YYYY-MM-DD` | JPY | `aung.thura@`, dup email |

## Pipeline

1. **Standardize** — rename columns to the canonical schema
   `customer_id, full_name, email, signup_date (ISO), spend_usd, source_file`;
   trim/collapse whitespace in names; lowercase emails; parse dates per
   source format; convert spend at fixed synthetic FX rates
   (EUR→USD 1.08, JPY→USD 0.0068).
2. **Reject with reason** — invalid/missing email, unparseable date,
   non-numeric spend → `output/exceptions.csv` (source, row number, reason,
   raw row). No silent drops.
3. **Merge + dedupe** — concat all sources, dedupe by email keeping the
   **earliest** signup; dropped duplicates are also logged to exceptions.

## Run

```bash
pip install -r requirements.txt
python3 etl.py
```

Sample-run summary on the committed inputs: 34 rows in → 24 clean,
7 invalid rejected, 3 duplicate emails dropped (exact numbers printed as
JSON each run).

## Outputs

- `output/merged_clean.csv` — canonical dataset
- `output/exceptions.csv` — every dropped row with a machine-readable reason

## Tests

```bash
python3 -m pytest tests/ -q
```

Covers column mapping, FX conversion, name/email normalization, each
rejection reason, earliest-signup dedupe, and an end-to-end run of the
sample inputs (row counts add up: 24 + 7 + 3 = 34).
