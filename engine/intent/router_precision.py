"""Precision beside recall for the router and gpt-oss-20b on the Amendment 15, 17 and 18 sets. Descriptive; no new model run.

    PYTHONPATH=. python -m engine.intent.router_precision --cache D:/ml-cache --out reports/intent/router_precision.json

The amendments asked only about recall, so their reports never said how often each system is wrong when it says "look at this". Here a
review counts as flagged when the router sends it to the LLM (needs_action yes or abstained, urgent, or p(yes) >= tau) or when the 20b
answers needs_action = yes. Labels are SILVER. Amendment 15 kept only the router's total, so its precision is the strict one (reviews
without a judge consensus count as wrong); for the other two sets both versions are given.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from app.core.classify import runtime

from engine.intent.daily_list import _llm_yes, measure_set
from engine.intent.fresh15_eval import load_llm, load_votes, rate
from engine.intent.fresh17_eval import THRESHOLDS, routes
from engine.labelling.pilot_diag import consensus_label

TAU = 0.07  # Amendment 17, reports/intent/a17/tau.json
SETS = {
    "a17_natural_mix": ("fresh17", "A", "s31/p7/fresh17_run2_pinned.npz", "s31/llm_a17_out"),
    "a18_4_5_stars": ("fresh18", "S", "s33/fresh18_run2_pinned.npz", "s33/llm20_f18_out"),
}


def flagged(mask: np.ndarray, gold: list[str | None]) -> dict:
    return measure_set(mask.astype(float), gold, 0.5)


def stored_set(cache: Path, name: str, block: str, npz: str, llm_dir: str) -> dict:
    items = json.loads(Path(f"reports/labelling/{name}/manifest.json").read_text(encoding="utf-8"))["items"]  # fmt: skip
    lab = json.loads(Path(f"reports/intent/labels_{name}/{name}_labels.json").read_text(encoding="utf-8"))["labels"]["needs_action"]  # fmt: skip
    with np.load(cache / npz) as z:
        if [str(x) for x in z["ids"]] != [r["id"] for r in items]:
            raise SystemExit(f"{name}: logits are for different items than the manifest")
        r1, r1_plus = routes(runtime.load_thresholds(THRESHOLDS), z["logits"], TAU)
    llm = load_llm(next((cache / llm_dir).rglob("shards")))
    ix = [k for k, r in enumerate(items) if r["block"] == block]
    ids = [items[k]["id"] for k in ix]
    if missing := [i for i in ids if i not in llm]:
        raise SystemExit(f"{name}: {len(missing)} gpt-oss-20b rows missing")
    gold = [lab.get(i) for i in ids]
    return {
        "router_r1_plus": flagged(r1_plus[ix], gold),
        "router_r1": flagged(r1[ix], gold),
        "gpt_oss_20b": flagged(np.array([_llm_yes(llm, i) for i in ids]), gold),
    }


def a15() -> dict:
    res = json.loads(Path("reports/intent/fresh15/result.json").read_text(encoding="utf-8"))
    man = json.loads(Path("reports/labelling/fresh15/manifest.json").read_text(encoding="utf-8"))
    ids = [r["id"] for r in man["items"]]
    votes = load_votes(Path("reports/labelling/fresh15/judges"), ids)
    gold = [consensus_label(list(votes[i].values())) for i in ids]
    if sum(g == "yes" for g in gold) != res["n_gold_yes"]:
        raise SystemExit("fresh15: the committed votes do not give the committed gold-yes count")
    llm = load_llm(Path("reports/intent/fresh15/llm_rows"))
    routed = res["report_only"]["routed_share_all_items"]["k"]
    caught = res["A_router_routing_recall"]["k"]
    return {
        "router_r1_strict_precision": rate(caught, routed),
        "router_r1_recall": rate(caught, res["n_gold_yes"]),
        "gpt_oss_20b": flagged(np.array([_llm_yes(llm, i) for i in ids]), gold),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = {"labels": "silver", "tau": TAU, "a15_natural_mix": a15()}
    out |= {k: stored_set(a.cache, *v) for k, v in SETS.items()}
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
