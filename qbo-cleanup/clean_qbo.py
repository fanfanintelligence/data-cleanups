#!/usr/bin/env python3
"""QuickBooks transaction cleanup demo.

Pipeline: load QBO export -> detect exact + near duplicates -> categorize
uncategorized transactions by description keywords -> reconcile against
bank statement -> write cleaned CSV + cleanup report.

All input data is synthetic (demo purposes, no real client data).
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))

CATEGORY_RULES = [
    (r"stripe|square|paypal.*sale", "Income", "Sales"),
    (r"deposit|wire in|receipt", "Income", "Sales"),
    (r"quickbooks|xero|aws|amazon web|github|notion", "Expenses", "Software"),
    (r"uber|lyft|taxi|airline|flight|hotel", "Expenses", "Travel"),
    (r"shell|chevron|fuel|gas station", "Expenses", "Travel"),
    (r"starbucks|restaurant|cafe|meals", "Expenses", "Meals & Entertainment"),
    (r"wage|payroll|contractor", "Expenses", "Wages"),
    (r"charge|fee|pos purchase|misc", "Expenses", "Other Misc"),
]


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def norm_desc(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def find_exact_duplicates(rows):
    seen = {}
    dupes = []
    for r in rows:
        key = (r["Date"], norm_desc(r["Description"]), r["Amount"], r["Account"])
        if key in seen:
            dupes.append((r["RefNo"], seen[key]))
        else:
            seen[key] = r["RefNo"]
    return dupes


def find_near_duplicates(rows, tol=0.02):
    """Same day/account and description overlap, or copy-suffixed RefNo."""
    dupes = []
    by_bucket = defaultdict(list)
    for r in rows:
        by_bucket[(r["Date"], r["Account"])].append(r)
    for bucket in by_bucket.values():
        for i in range(len(bucket)):
            for j in range(i + 1, len(bucket)):
                a, b = bucket[i], bucket[j]
                da, db = norm_desc(a["Description"]), norm_desc(b["Description"])
                tokens_a = set(da.split())
                tokens_b = set(db.split())
                overlap = tokens_a & tokens_b
                same_amt = abs(float(a["Amount"]) - float(b["Amount"])) < tol
                if (overlap and same_amt) or "-COPY" in a["RefNo"] or "-COPY" in b["RefNo"]:
                    dupes.append((a["RefNo"], b["RefNo"]))
    return dupes


def categorize(rows):
    filled = 0
    for r in rows:
        if r.get("Category"):
            continue
        desc = norm_desc(r["Description"])
        for pattern, cat, sub in CATEGORY_RULES:
            if re.search(pattern, desc):
                r["Category"] = cat
                r["SubAccount"] = sub
                filled += 1
                break
        else:
            r["Category"] = "Uncategorized"
            r["SubAccount"] = ""
    return filled


def reconcile(rows, statements):
    """Match cleaned rows against statement lines by day+account+amount."""
    unmatched = []
    pool = defaultdict(list)
    for acct, srows in statements.items():
        for s in srows:
            pool[(s["Date"], acct)].append(s)
    matched = 0
    for r in rows:
        if r["Category"] == "Uncategorized":
            continue
        key = (r["Date"], r["Account"])
        hit = next((s for s in pool.get(key, [])
                    if abs(float(s["Amount"]) - float(r["Amount"])) < 0.005), None)
        if hit:
            pool[key].remove(hit)
            matched += 1
        else:
            unmatched.append(r["RefNo"])
    leftovers = sum(len(v) for v in pool.values())
    return matched, unmatched, leftovers


def main(in_dir=None, out_dir=None):
    in_dir = in_dir or os.path.join(HERE, "input")
    out_dir = out_dir or os.path.join(HERE, "output")
    rows = load_rows(os.path.join(in_dir, "qbo_export.csv"))
    exact = find_exact_duplicates(rows)
    near = find_near_duplicates(rows)
    drop = set(b for a, b in exact)
    drop |= set(b for a, b in near if b.endswith("-COPY"))
    kept = [r for r in rows if r["RefNo"] not in drop]
    filled = categorize(kept)

    statements = {}
    for fn in os.listdir(in_dir):
        if fn.startswith("statement_"):
            acct = fn[len("statement_"):-len(".csv")].replace("_", " ").title()
            statements[acct] = load_rows(os.path.join(in_dir, fn))
    matched, unmatched, leftovers = reconcile(kept, statements)

    with open(os.path.join(out_dir, "qbo_clean.csv"), "w", newline="") as f:
        cols = ["Date", "RefNo", "Description", "Amount", "Account",
                "Category", "SubAccount"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(kept)

    report = {
        "input_rows": len(rows),
        "exact_duplicate_pairs": len(exact),
        "near_duplicate_pairs": len(near),
        "rows_removed": len(rows) - len(kept),
        "rows_kept": len(kept),
        "transactions_categorized": filled,
        "still_uncategorized": sum(1 for r in kept if r["Category"] == "Uncategorized"),
        "statement_lines_matched": matched,
        "transactions_unmatched": len(unmatched),
        "statement_lines_unmatched": leftovers,
    }
    with open(os.path.join(out_dir, "cleanup_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    main(*sys.argv[1:])
