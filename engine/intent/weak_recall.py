"""Why 4-5 star beauty and food problems are missed: training examples, and what run 4's extra ones did (GG, 2026-12-28). Descriptive.

    PYTHONPATH=. python -m engine.intent.weak_recall --scale <private scale.jsonl> --run2 <logits.npz> \
        --run4 <fresh16_run4.npz> --run4-thresholds <json> --out reports/intent/fresh19/weak_recall.json

Our model alone at p >= 0.5, runs 2 (served) and 4 (extra 4-5 star data, never promoted), on fresh16 reviews with 4-5 stars. fresh16 has been
used before and has few positives per category, so this gives a direction and no verdict. Ids and numbers only.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

CATEGORIES = ("apparel", "beauty", "food")


def compare(gold: list[str | None], a: np.ndarray, b: np.ndarray) -> dict:
    """gold: yes / no / None. a = run 2 flags, b = run 4 flags, on the same reviews."""
    yes, known = np.array([g == "yes" for g in gold]), np.array([g is not None for g in gold])

    def one(f: np.ndarray) -> dict:
        tp = int((f & yes).sum())
        return {
            "found": tp,
            "of": int(yes.sum()),
            "listed": int((f & known).sum()),
            "listed_incl_split": int(f.sum()),
        }

    return {
        "run2": one(a),
        "run4": one(b),
        "found_only_by_run4": int((yes & b & ~a).sum()),
        "found_only_by_run2": int((yes & a & ~b).sum()),
    }


def main() -> None:
    # Imported here: these need scikit-learn, which CI does not install.
    from app.core.classify import runtime

    from engine.intent.a17_tau import r1_logits
    from engine.intent.fresh17_eval import THRESHOLDS

    ap = argparse.ArgumentParser()
    for x in ("scale", "run2", "run4", "run4-thresholds", "out"):
        ap.add_argument(f"--{x}", type=Path, required=True)
    a = ap.parse_args()

    def js(p: str) -> dict:
        return json.loads(Path(p).read_text(encoding="utf-8"))

    with a.scale.open(encoding="utf-8") as f:
        texts = {r["id"]: r for r in map(json.loads, f)}
    counts: dict[str, dict] = {}
    train = js("reports/intent/labels/labels.json")["labels"]["train"]["needs_action"]
    extra_meta = {r["id"]: r for r in js("reports/labelling/train16/manifest.json")["items"]}
    extra = js("reports/intent/labels_fresh16/train16_labels.json")["labels"]["needs_action"]
    for name, labels, meta in (
        ("run2_training", train, texts),
        ("run4_additions_before_80_20_split", extra, extra_meta),
    ):
        c = Counter((meta[i]["category"], v) for i, v in labels.items() if (meta[i]["stars"] or 0) >= 4)  # fmt: skip
        counts[name] = {k: {"problem": c[k, "yes"], "fine": c[k, "no"]} for k in CATEGORIES}
    t1 = Counter((extra_meta[i]["category"], v) for i, v in extra.items() if extra_meta[i]["block"] == "T1")  # fmt: skip
    counts["keyword_mined_part"] = {k: {"problem": t1[k, "yes"], "fine": t1[k, "no"]} for k in CATEGORIES}  # fmt: skip

    items = js("reports/labelling/fresh16/manifest.json")["items"]
    gold = js("reports/intent/labels_fresh16/fresh16_labels.json")["labels"]["needs_action"]
    flags = []
    for path, key, th in (
        (a.run2, "pinned", Path(THRESHOLDS)),
        (a.run4, "logits", a.run4_thresholds),
    ):
        with np.load(path) as z:
            if [str(x) for x in z["ids"]] != [r["id"] for r in items]:
                raise SystemExit(f"{path} is for different items than the manifest")
            flags.append(r1_logits(runtime.load_thresholds(th), z[key])[1] >= 0.5)
    res: dict = {"n_problem_examples_4_5_stars": counts, "fresh16_4_5_stars": {}}
    for cat in (*CATEGORIES, "all"):
        ix = [k for k, r in enumerate(items) if r["block"][0] in "AB" and r["stars"] >= 4 and cat in (r["category"], "all")]  # fmt: skip
        res["fresh16_4_5_stars"][cat] = compare([gold.get(items[k]["id"]) for k in ix], flags[0][ix], flags[1][ix])  # fmt: skip
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
