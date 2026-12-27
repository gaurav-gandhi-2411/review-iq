"""Build the Judge.me test-store seed CSV (50 reviews) from the CC0 apparel corpus, leakage-checked.

    .venv/Scripts/python.exe scripts/build_judgeme_seed_csv.py \
        --corpus D:/ml-cache/review-corpus --out ops/judgeme/seed-reviews.csv

Source: Women's E-Commerce Clothing Reviews (Kaggle nicapotato), CC0-1.0 (engine/labelling/pilot_sample.py
SOURCES). Only CC0 rows are used: the Flipkart vernacular subset mixes non-CC0 corpora and is excluded.

Leakage: a row is dropped when its content hash (`text_sha`, on the raw and on the `clean`ed text) is a
sealed hash, a ledger entry (any pilot, training, validation or train16 item) or a ledger exclusion. So the
CSV holds no sealed item and nothing used to train or tune; `python -m engine.labelling.leakage_ledger check`
re-verifies the committed file.

Columns follow Judge.me's own importer sample (judge.me/pages/direct_import_sample.csv, fetched 2026-12-17):
title, body, rating, review_date, reviewer_name, reviewer_email, product_id, product_handle, reply,
picture_urls. Reviewer names and @example.com emails are synthetic. Deterministic (seed 42).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from engine.labelling.leakage_ledger import LEDGER, exclusions, sealed_hashes
from engine.labelling.pilot_sample import clean
from engine.labelling.textnorm import is_known, text_sha, with_keys

SEED = 42
HEADER = [
    "title",
    "body",
    "rating",
    "review_date",
    "reviewer_name",
    "reviewer_email",
    "product_id",
    "product_handle",
    "reply",
    "picture_urls",
]
# Three products GG creates in the dev store, with exactly these handles (Judge.me drops rows whose
# product handle does not exist in the store).
PRODUCTS = {
    "Dresses": "linen-wrap-dress",
    "Knits": "everyday-cotton-top",
    "Blouses": "everyday-cotton-top",
    "Jeans": "high-rise-straight-jeans",
    "Pants": "high-rise-straight-jeans",
}
# Stars -> count. Low stars are over-represented on purpose: the test is about reviews that need action.
QUOTA = {1: 9, 2: 9, 3: 8, 4: 9, 5: 15}
# A 1-2 star review "needs action" when it names something the brand can act on (defect, fit, return,
# delivery, skin reaction). Keyword match only: this is test data, not a label.
ACTION = re.compile(
    r"\b(return(ed|ing)?|refund|rip(ped)?|tore|torn|hole|broke|broken|defect\w*|fell apart|unravel\w*|"
    r"seam|stain\w*|smell\w*|itch\w*|rash|shrank|shrunk|faded|wrong size|runs? (small|large|big)|"
    r"zipper|button|pilling|pilled|never arrived|missing)\b",
    re.I,
)
MIN_LEN, MAX_LEN = 40, 900


def blocked_hashes() -> set[str]:
    led = json.loads(LEDGER.read_text(encoding="utf-8"))
    entries = set(led.get("entries", {}))
    return with_keys(entries | sealed_hashes() | exclusions())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    src = next(a.corpus.glob("nicapotato_*/Womens*.csv"))
    df = pd.read_csv(src)
    df = df[df["Class Name"].isin(PRODUCTS) & df["Review Text"].notna()].copy()
    df["body"] = df["Review Text"].map(clean)
    df = df[df["body"].str.len().between(MIN_LEN, MAX_LEN)]
    blocked = blocked_hashes()
    raw_hit = df["Review Text"].astype(str).map(text_sha).isin(blocked)
    clean_hit = df["body"].map(lambda t: is_known(t, blocked))
    dropped = int((raw_hit | clean_hit).sum())
    df = df[~(raw_hit | clean_hit)].drop_duplicates("body")

    rng = random.Random(SEED)
    picked: list[pd.Series] = []
    for stars, n in QUOTA.items():
        pool = df[df["Rating"] == stars]
        idx = sorted(pool.index)
        rng.shuffle(idx)
        if stars <= 2:  # at least two thirds of each low-star quota names an actionable problem
            act = [i for i in idx if ACTION.search(pool.at[i, "body"])]
            rest = [i for i in idx if i not in set(act)]
            k = -(-2 * n // 3)
            chosen = act[:k] + rest[: n - k]
        else:
            chosen = idx[:n]
        picked += [pool.loc[i] for i in chosen]
    rng.shuffle(picked)

    start = datetime(2026, 9, 1, 9, 0, 0)
    rows = []
    for k, r in enumerate(picked, 1):
        when = start + timedelta(days=rng.randrange(0, 105), minutes=rng.randrange(0, 600))
        title = "" if pd.isna(r["Title"]) else clean(r["Title"])
        rows.append(
            {
                "title": title,
                "body": r["body"],
                "rating": int(r["Rating"]),
                "review_date": when.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "reviewer_name": f"Test Reviewer {k:02d}",
                "reviewer_email": f"test{k:02d}@example.com",
                "product_id": "",
                "product_handle": PRODUCTS[r["Class Name"]],
                "reply": "",
                "picture_urls": "",
            }
        )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        w.writerows(rows)
    n_action = sum(1 for x in rows if x["rating"] <= 2 and ACTION.search(x["body"]))
    print(
        json.dumps(
            {
                "rows": len(rows),
                "by_rating": {s: sum(x["rating"] == s for x in rows) for s in QUOTA},
                "low_star_actionable": n_action,
                "by_product": {
                    h: sum(x["product_handle"] == h for x in rows)
                    for h in sorted(set(PRODUCTS.values()))
                },
                "dropped_by_leakage_ledger": dropped,
                "blocked_hashes": len(blocked),
                "source": src.name,
            }
        )
    )


if __name__ == "__main__":
    main()
