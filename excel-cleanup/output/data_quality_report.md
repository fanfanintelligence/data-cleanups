# Data Quality Report — orders_dirty.csv

Synthetic demo dataset (AI-assisted). No real customer data.

| Metric | Value |
|---|---|
| Rows in (dirty) | 140 |
| Rows out (clean, deduped by order_id) | 120 |
| Duplicate rows removed | 20 |
| Missing emails | 10 |
| Unparseable dates | 3 |
| Unparseable amounts | 0 |
| Invalid statuses | 0 |

## Cleaned date range

- 2024-01-02 → 2024-12-27 (118 parseable dates)

## Status distribution (after cleanup)

| status | count |
|---|---|
| cancelled | 30 |
| delivered | 34 |
| pending | 30 |
| shipped | 26 |

## Rules applied

- Strip whitespace; lowercase `email` and `status`.
- Deduplicate on `order_id`, keeping the first occurrence.
- Dates: accept ISO / US slash / day-first slash (day > 12 disambiguates).
- Amounts: strip currency symbols and thousands separators → float.
- Quantity coerced to nullable integer.
