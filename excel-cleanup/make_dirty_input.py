"""Generate the synthetic dirty orders CSV (seeded, reproducible).

Produces input/orders_dirty.csv with: exact duplicate rows, soft duplicates
(same order_id + whitespace/case noise), missing emails, mixed date formats,
currency-formatted amounts, and status casing noise.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 42
N_BASE = 120
COLUMNS = ["order_id", "customer", "email", "order_date", "amount", "quantity", "status"]

FIRST = ["Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack"]
LAST = ["Smith", "Lee", "Garcia", "Chen", "Patel", "Kim", "Muller", "Santos", "Novak", "Ali"]
STATUSES = ["pending", "shipped", "delivered", "cancelled"]


def build_rows(seed: int = SEED):
    rng = random.Random(seed)
    rows = []
    for i in range(N_BASE):
        oid = 1000 + i
        first, last = rng.choice(FIRST), rng.choice(LAST)
        email = f"{first.lower()}.{last.lower()}{rng.randint(1, 99)}@example.com"
        date = f"2024-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        amount = f"{rng.uniform(10, 2000):.2f}"
        rows.append([f"ORD-{oid}", f"{first} {last}", email, date, amount,
                     str(rng.randint(1, 10)), rng.choice(STATUSES)])

    def sample_idx(n):
        return rng.sample(range(len(rows)), n)

    # exact duplicate rows
    for _ in range(12):
        rows.append(list(rng.choice(rows)))
    # soft duplicates: same order_id, whitespace + uppercase noise
    for _ in range(8):
        r = list(rng.choice(rows))
        r[1] = f"  {r[1]} "
        r[2] = r[2].upper()
        rows.append(r)
    # missing emails
    for i in sample_idx(10):
        rows[i][2] = ""
    # messy dates (day-first slash always has day > 12 so parsing is unambiguous)
    for i in sample_idx(9):
        y, m, d = rows[i][3].split("-")
        style = rng.random()
        if style < 0.4:
            rows[i][3] = f"{m}/{d}/{y}"
        elif style < 0.7:
            rows[i][3] = f"{int(d) + 12:02d}/{m}/{y}"
        else:
            rows[i][3] = "not-a-date"
    # currency-formatted amounts
    for i in sample_idx(12):
        rows[i][4] = f"${float(rows[i][4]):,.2f}"
    # status casing noise
    for i in sample_idx(10):
        rows[i][6] = rows[i][6].upper()
    return rows


def main(out_path=None):
    out = Path(out_path) if out_path else HERE / "input" / "orders_dirty.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        w.writerows(rows)
    print(f"wrote {len(rows)} rows -> {out}")
    return out


if __name__ == "__main__":
    main()
