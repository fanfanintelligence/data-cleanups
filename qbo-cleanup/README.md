# QuickBooks Transaction Cleanup (demo)

Cleans a QuickBooks Online transaction export:

1. **Duplicate detection** — exact matches (date+description+amount+account) and
   near matches (same day/account with overlapping description or copy RefNos).
2. **Auto-categorization** — keyword rules fill empty Category/SubAccount fields
   (Income/Sales, Expenses/Software, Travel, Meals, Wages, Other).
3. **Bank reconciliation** — matches cleaned transactions against statement
   lines by day/account/amount and lists two-sided leftovers.

## Run

```bash
python3 clean_qbo.py            # reads input/, writes output/
python3 -m pytest tests -q      # checks duplicate counts and reconcile math
```

## Outputs

- `output/qbo_clean.csv` — deduped, categorized transactions
- `output/cleanup_report.json` — before/after counts per step

> All input data is synthetic (generated for this demo, no real client data).
