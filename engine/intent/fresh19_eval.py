"""Amendment 19: score the two-model rule on fresh19, ONCE. Rule and pass marks: docs/specs/review-intent.md, Amendment 19.

    PYTHONPATH=. python -m engine.intent.fresh19_eval --manifests reports/labelling/fresh19/manifest.json \
        --labels reports/intent/labels_fresh19/fresh19_labels.json --run2 <dir with logits.npz, run_result.json> \
        --llm20 <dir with shards/, status.json> --out reports/intent/fresh19/result.json

A review is listed when the served model's calibrated p(needs_action = yes) >= 0.5 AND gpt-oss-20b answers needs_action = yes. An empty
20b answer is not a yes. Refuses to run if the result exists, if the labels are not committed, or if a build or model is not the pinned
one. Ids and numbers only.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from app.core.classify import runtime

from engine.intent.a17_tau import r1_logits
from engine.intent.daily_list import measure_set
from engine.intent.fresh15_eval import load_llm
from engine.intent.fresh17_eval import THRESHOLDS
from engine.intent.fresh18_eval import is_empty, says_yes
from engine.labelling.panel_pin import PINNED_SHA256

LISTING_P = 0.5
STRICT_P = 0.95  # the S40 threshold, reported as an arm
ARMS = ("two_model", "gpt_oss_20b", "model_0_50", "model_0_95")
PASS_MARKS = {"N": {"precision": 0.80, "recall": 0.60}, "S": {"precision": 0.80, "recall": 0.50}}
MIN_POSITIVES = 300
N_BOOT, SEED = 10_000, 42
# served run 2, static int8: the file Amendments 17 and 18 scored
MODEL_SHA256 = "33158169d014fb424b1284dd32474863a62503530b618e4bf3db39210044b414"
LLM_DIGEST = "f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe"


def arm_flags(p: np.ndarray, llm_yes: np.ndarray) -> dict[str, np.ndarray]:
    return {
        "two_model": (p >= LISTING_P) & llm_yes,
        "gpt_oss_20b": llm_yes.copy(),
        "model_0_50": p >= LISTING_P,
        "model_0_95": p >= STRICT_P,
    }


def sent_to_llm(p: np.ndarray) -> dict[str, float]:
    """Share of reviews each arm sends to an LLM. The two-model rule asks the 20b only about reviews our model already flags."""
    return {"two_model": round(float((p >= LISTING_P).mean()), 4), "gpt_oss_20b": 1.0, "model_0_50": 0.0, "model_0_95": 0.0}  # fmt: skip


def paired(flags: dict[str, np.ndarray], gold: list[str | None]) -> dict:
    """two_model minus each other arm, percentile 95 percent intervals from resampling reviews.

    A review matters only through (gold, which arms list it), so resampling reviews is a multinomial over those cells.
    """
    g = np.array([{"yes": 1, "no": 0, None: 2}[x] for x in gold])
    code = g + 3 * sum(flags[a].astype(int) << k for k, a in enumerate(ARMS))
    cells, count = np.unique(code, return_counts=True)
    draws = np.random.default_rng(SEED).multinomial(len(g), count / len(g), size=N_BOOT)
    table = np.vstack([count, draws]).astype(float)  # row 0 is the observed sample
    gold_c, arms_c = cells % 3, cells // 3

    def stats(k: int) -> dict[str, np.ndarray]:
        on = (arms_c >> k) & 1 == 1
        tp, listed = table[:, on & (gold_c == 1)].sum(1), table[:, on].sum(1)
        known = table[:, on & (gold_c != 2)].sum(1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return {
                "precision": tp / known,
                "precision_no_consensus_as_wrong": tp / listed,
                "recall": tp / table[:, gold_c == 1].sum(1),
                "list_per_1000": 1000 * listed / len(g),
            }

    base = stats(0)
    out: dict = {}
    for k, arm in enumerate(ARMS[1:], start=1):
        other = stats(k)
        out[f"two_model_minus_{arm}"] = {
            m: {
                "delta": round(float((base[m] - other[m])[0]), 4),
                "boot95": [round(float(x), 4) for x in np.nanpercentile((base[m] - other[m])[1:], [2.5, 97.5])],
            }
            for m in base
        }  # fmt: skip
    return out


def passes(block: str, m: dict, precision_key: str) -> dict:
    mark = PASS_MARKS[block]
    p, r = m[precision_key]["rate"], m["recall"]["rate"]
    return {
        "precision_met": p is not None and p >= mark["precision"],
        "recall_met": r is not None and r >= mark["recall"],
    }


def evaluate(items: list[dict], gold_of: dict, p: np.ndarray, llm: dict, excluded: set[str]) -> dict:  # fmt: skip
    keep = [k for k, r in enumerate(items) if r["sha"] not in excluded]
    res: dict = {"n_items": len(items), "excluded_by_ledger": len(items) - len(keep), "blocks": {}}
    for block in PASS_MARKS:
        ix = [k for k in keep if items[k]["block"].startswith(block)]
        gold = [gold_of.get(items[k]["id"]) for k in ix]
        rows = [llm[items[k]["id"]] for k in ix]
        flags = arm_flags(p[ix], np.array([says_yes(r) for r in rows]))
        by_cat: dict = {}
        for cat in sorted({items[k]["category"] for k in ix}):
            sel = [j for j, k in enumerate(ix) if items[k]["category"] == cat]
            by_cat[cat] = measure_set(flags["two_model"][sel].astype(float), [gold[j] for j in sel], 0.5)  # fmt: skip
        res["blocks"][block] = {
            "arms": {a: measure_set(flags[a].astype(float), gold, 0.5) for a in ARMS},
            "share_sent_to_llm": sent_to_llm(p[ix]),
            "paired": paired(flags, gold),
            "llm_empty": sum(is_empty(r) for r in rows),
            "size_rule_met": sum(g == "yes" for g in gold) >= MIN_POSITIVES,
            "two_model_by_category": by_cat,
        }
    verdicts = {}
    for name, key in (("primary", "precision"), ("strict", "precision_no_consensus_as_wrong")):
        per = {b: passes(b, v["arms"]["two_model"], key) for b, v in res["blocks"].items()}
        verdicts[name] = {"blocks": per, "pass": all(all(v.values()) for v in per.values())}
    firm = all(v["arms"]["two_model"]["precision"]["wilson95"][0] >= 0.80 for v in res["blocks"].values())  # fmt: skip
    res["verdict"] = {
        "PASS": verdicts["primary"]["pass"],
        "firm": verdicts["primary"]["pass"] and firm,
        "strict_PASS": verdicts["strict"]["pass"],
        "detail": verdicts,
    }
    return res


def check_inputs(run2: dict, llm_status: dict) -> None:
    if not run2["model_sha256"] == MODEL_SHA256:
        raise SystemExit("the classifier file is not the served run-2 model")
    if llm_status.get("ollama_sha256") != PINNED_SHA256:
        raise SystemExit("gpt-oss-20b did not run on the pinned Ollama build")
    if [t.get("digest") for t in llm_status.get("tags", [])] != [LLM_DIGEST]:
        raise SystemExit("gpt-oss-20b is not the model file used in Amendment 18")


def committed(path: Path) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"HEAD:{path.as_posix()}"], capture_output=True, check=False).returncode == 0 and subprocess.run(["git", "diff", "--quiet", "HEAD", "--", path.as_posix()], check=False).returncode == 0  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifests", type=Path, nargs="+", required=True)
    ap.add_argument("--labels", type=Path, nargs="+", required=True)
    ap.add_argument("--run2", type=Path, nargs="+", required=True)
    ap.add_argument("--llm20", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f"{a.out} exists: Amendment 19 is scored once")
    if not all(committed(p) for p in [*a.labels, *a.manifests]):
        raise SystemExit("commit the manifests and labels before scoring")
    th = runtime.load_thresholds(THRESHOLDS)
    items, probs, gold, llm = [], [], {}, {}
    for man, lab, r2, l20 in zip(a.manifests, a.labels, a.run2, a.llm20, strict=True):
        part = json.loads(man.read_text(encoding="utf-8"))["items"]
        check_inputs(json.loads((r2 / "run_result.json").read_text(encoding="utf-8")), json.loads((l20 / "status.json").read_text(encoding="utf-8")))  # fmt: skip
        with np.load(r2 / "logits.npz") as z:
            if [str(x) for x in z["ids"]] != [r["id"] for r in part]:
                raise SystemExit("logits are for different items than the manifest")
            probs.append(r1_logits(th, z["pinned"])[1])
        items += part
        gold |= json.loads(lab.read_text(encoding="utf-8"))["labels"]["needs_action"]
        llm |= load_llm(l20 / "shards")
    if missing := [r["id"] for r in items if r["id"] not in llm]:
        raise SystemExit(f"{len(missing)} items have no gpt-oss-20b row")
    from engine.labelling.leakage_ledger import exclusions

    res = {"spec": "docs/specs/review-intent.md Amendment 19", "thresholds_sha256": th.sha256}
    res |= evaluate(items, gold, np.concatenate(probs), llm, exclusions())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res["verdict"]))


if __name__ == "__main__":
    main()
