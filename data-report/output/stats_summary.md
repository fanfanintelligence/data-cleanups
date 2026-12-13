# Sales Data Report (synthetic demo)

- Rows: **10000** | Date range: 2025-01-01 → 2025-12-31
- Total revenue: **$23,376,559.61**
- Revenue mean / median: $2,337.66 / $1,157.00
- Units sold: 253,397
- Anomalies flagged (per-product revenue > Q3 + 3·IQR): **38**

## Monthly revenue

| month | revenue (USD) |
|---|---|
| 2025-01 | 1,693,373.71 |
| 2025-02 | 1,875,172.52 |
| 2025-03 | 2,262,025.64 |
| 2025-04 | 2,303,734.32 |
| 2025-05 | 2,436,310.19 |
| 2025-06 | 2,123,367.81 |
| 2025-07 | 1,926,082.58 |
| 2025-08 | 1,637,765.61 |
| 2025-09 | 1,545,820.07 |
| 2025-10 | 1,611,386.77 |
| 2025-11 | 1,868,111.94 |
| 2025-12 | 2,093,408.45 |

## Revenue by product

| product | revenue (USD) |
|---|---|
| sensor-k | 10,948,530.00 |
| gadget-x | 6,382,415.00 |
| gadget-y | 3,669,470.00 |
| widget-b | 1,193,953.50 |
| widget-a | 839,460.06 |
| cable-m | 342,731.05 |

## Charts

- `monthly_revenue.png`
- `revenue_by_region.png`
- `anomalies_scatter.png`

_Synthetic dataset, seeded generator — rerun produces identical output._
