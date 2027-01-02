"""Star-baseline comparison, step 1: pick the dated reviews (docs/specs/s41-baseline-comparison.md, "Data").

    PYTHONPATH=. python -m engine.intent.star_baseline_items --reviews <Reviews.csv> --out-dir <private dir> --manifest <json>

Writes the private `items.jsonl` {id, text} for scoring, and a manifest without text: id, product, day, stars, hash. User names and ids are never
read. Nothing about ratings or complaints is printed.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from engine.labelling.textnorm import clean, load_keys, text_key, text_sha

MIN_REVIEWS = 100
SECONDS_PER_DAY = 86_400


def select(rows: Iterable[dict], known: set[str], min_reviews: int = MIN_REVIEWS) -> list[dict]:
    """First copy of each text in file order, minus every review the ledger knows, for products with enough reviews left."""
    seen: set[str] = set()
    by_product: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        key = text_key(r["Text"])
        if key in seen:
            continue
        seen.add(key)
        if key in known:
            continue
        text = clean(r["Text"])
        by_product[r["ProductId"]].append(
            {
                "id": f"star19-{int(r['Id']):06d}",
                "product": r["ProductId"],
                "day": int(r["Time"]) // SECONDS_PER_DAY,
                "stars": int(r["Score"]),
                "sha": text_sha(text),
                "text": text,
            }
        )
    kept = [p for p, v in by_product.items() if len(v) >= min_reviews]
    return [
        r for p in sorted(kept) for r in sorted(by_product[p], key=lambda x: (x["day"], x["id"]))
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviews", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    a = ap.parse_args()
    known = set(load_keys().values())
    if not known:
        raise SystemExit("the ledger's text keys are empty: refusing to draw without exclusions")
    with a.reviews.open(encoding="utf-8", newline="") as f:
        items = select(csv.DictReader(f), known)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    with (a.out_dir / "items.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(
            json.dumps({"id": r["id"], "text": r["text"]}, ensure_ascii=False) + "\n" for r in items
        )
    a.manifest.parent.mkdir(parents=True, exist_ok=True)
    meta = [{k: v for k, v in r.items() if k != "text"} for r in items]
    a.manifest.write_text(
        json.dumps({"spec": "docs/specs/s41-baseline-comparison.md", "items": meta}) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"reviews": len(items), "products": len({r["product"] for r in items})}))


if __name__ == "__main__":
    main()
