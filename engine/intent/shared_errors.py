"""Do gpt-oss-20b or our own model share mistakes with the four judges of fresh19? Report only (GG, 2026-12-28); changes no verdict.

    PYTHONPATH=. python -m engine.intent.shared_errors --panel <dir of judge jsonl> --run2 <dir> --llm20 <dir> --out <json>

Fixed before any agreement figure was looked at (the Amendment 19 precision and recall were already known):

1. Agreement of each pair of raters, on reviews both answered: raw share, Cohen's kappa, and agreement on "yes" (Dice: 2 x both yes / all yes
   answers). Kappa and yes-agreement decide the reading, because almost all reviews are "no" and raw agreement is then high for anyone.
2. "Closer than the judges are" = mean over the four 20b-judge pairs minus mean over the six judge-judge pairs, with a 95 percent interval.
3. Like-for-like swap, for the size of any inflation. For each judge j the truth is the majority of the OTHER three. Among reviews our model
   flags, compare the precision of gpt-oss-20b as second reader with that of judge j as second reader. A judge is a member of the family whose
   shared mistakes we fear, so 20b scoring higher than a judge would be the size of the extra flattery. Mistakes that all five models
   share stay invisible: only people can measure those.
4. Break-even: how many confirmed listed reviews must really be wrong before precision drops under 0.80.
5. Descriptive, for the brand-needs list: which model misses the 4-5 star problems, and what a second tier would hold.

Intervals: 10,000 resamples of reviews, seed 42. Ids and numbers only.
"""

from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np

JUDGES = ("llama31_8b", "qwen3_8b", "gemma2_9b", "mistral_7b")
RATERS = (*JUDGES, "gpt_oss_20b", "our_model")
NO, YES, NONE = 0, 1, 2
N_BOOT, SEED, MARK = 10_000, 42, 0.80


def cells(votes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """votes: reviews x raters. -> (distinct vote patterns, counts: row 0 observed, then the resamples)."""
    patterns, count = np.unique(votes, axis=0, return_counts=True)
    draws = np.random.default_rng(SEED).multinomial(len(votes), count / len(votes), size=N_BOOT)
    return patterns, np.vstack([count, draws]).astype(float)


def summary(x: np.ndarray) -> dict:
    lo, hi = np.nanpercentile(x[1:], [2.5, 97.5])
    return {"value": round(float(x[0]), 4), "boot95": [round(float(lo), 4), round(float(hi), 4)]}


def pair_agreement(pat: np.ndarray, tab: np.ndarray, a: int, b: int) -> dict[str, np.ndarray]:
    def n(x: int, y: int) -> np.ndarray:
        return tab[:, (pat[:, a] == x) & (pat[:, b] == y)].sum(1)

    yy, nn, yn, ny = n(YES, YES), n(NO, NO), n(YES, NO), n(NO, YES)
    tot = yy + nn + yn + ny
    raw = (yy + nn) / tot
    chance = ((yy + yn) * (yy + ny) + (nn + ny) * (nn + yn)) / tot**2
    return {
        "raw": raw,
        "kappa": (raw - chance) / (1 - chance),
        "yes_agreement": 2 * yy / (2 * yy + yn + ny),
    }


def majority(pat: np.ndarray, columns: list[int], need: int) -> np.ndarray:
    """YES or NO if at least `need` of the columns say so, else NONE."""
    v = pat[:, columns]
    return np.where((v == YES).sum(1) >= need, YES, np.where((v == NO).sum(1) >= need, NO, NONE))


def precision_recall(tab: np.ndarray, listed: np.ndarray, gold: np.ndarray) -> dict:
    tp = tab[:, listed & (gold == YES)].sum(1)
    return {
        "precision": tp / tab[:, listed & (gold != NONE)].sum(1),
        "recall": tp / tab[:, gold == YES].sum(1),
        "listed": tab[:, listed].sum(1),
    }


def break_even(tp: int, n: int, mark: float = MARK) -> int:
    """Smallest number of confirmed reviews that must be wrong for tp/n to fall below the mark."""
    return next(k for k in range(tp + 1) if (tp - k) / n < mark)


def analyse(votes: np.ndarray) -> dict:
    pat, tab = cells(votes)
    ix = {r: k for k, r in enumerate(RATERS)}
    ag = {(a, b): pair_agreement(pat, tab, ix[a], ix[b]) for a, b in combinations(RATERS, 2)}

    def mean(pairs: list[tuple[str, str]], m: str) -> np.ndarray:
        return np.mean([ag[p][m] for p in pairs], axis=0)

    judge_pairs = list(combinations(JUDGES, 2))
    res: dict = {
        "n": len(votes),
        "pairs": {f"{a}|{b}": {m: summary(x) for m, x in v.items()} for (a, b), v in ag.items()},
    }
    for m in ("raw", "kappa", "yes_agreement"):
        base = mean(judge_pairs, m)
        res[m] = {"judges_with_each_other": summary(base)}
        for j in JUDGES:
            res[m][f"{j}_with_other_judges"] = summary(mean([p for p in judge_pairs if j in p], m))
        for r in ("gpt_oss_20b", "our_model"):
            x = mean([(j, r) for j in JUDGES], m)
            res[m][f"{r}_with_judges"] = summary(x)
            res[m][f"{r}_minus_judges"] = summary(x - base)
    flagged, says20 = pat[:, ix["our_model"]] == YES, pat[:, ix["gpt_oss_20b"]] == YES
    swap: dict = {}
    parts: dict[str, list[np.ndarray]] = {"precision": [], "recall": [], "listed": []}
    for j in JUDGES:
        gold = majority(pat, [ix[k] for k in JUDGES if k != j], 2)
        a = precision_recall(tab, flagged & says20, gold)
        b = precision_recall(tab, flagged & (pat[:, ix[j]] == YES), gold)
        swap[j] = {"with_20b": {m: summary(x) for m, x in a.items()}, "with_judge": {m: summary(x) for m, x in b.items()}}  # fmt: skip
        for m in parts:
            parts[m].append(a[m] - b[m])
        # Added after the first run, on the verifier's advice: the mean hides that the judges differ in strictness.
        swap[j]["difference"] = {m: summary(a[m] - b[m]) for m in parts}
    swap["mean_20b_minus_judge"] = {m: summary(np.mean(v, axis=0)) for m, v in parts.items()}
    res["swap"] = swap
    gold = majority(pat, [ix[j] for j in JUDGES], 3)
    count, listed = tab[0], flagged & says20
    tp, known = int(count[listed & (gold == YES)].sum()), int(count[listed & (gold != NONE)].sum())
    res["break_even"] = {"confirmed": tp, "judged": known, "must_be_wrong": break_even(tp, known)}
    return res


def describe(votes: np.ndarray, p: np.ndarray) -> dict:
    """Who misses the problems, and what is in each possible tier."""
    m, g20 = votes[:, 5] == YES, votes[:, 4] == YES
    gold = majority(votes, [0, 1, 2, 3], 3)
    yes = gold == YES

    def tier(on: np.ndarray) -> dict:
        n = int(on.sum())
        return {
            "n": n,
            "per_1000": round(1000 * n / len(votes), 1),
            "confirmed": int((on & yes).sum()),
            "judges_split": int((on & (gold == NONE)).sum()),
            "wrong": int((on & (gold == NO)).sum()),
        }

    return {
        "problems": int(yes.sum()),
        "found": int((yes & m & g20).sum()),
        "missed_by_our_model_only": int((yes & ~m & g20).sum()),
        "missed_by_20b_only": int((yes & m & ~g20).sum()),
        "missed_by_both": int((yes & ~m & ~g20).sum()),
        "list": tier(m & g20),
        "list_p_at_least_0_95": tier(m & g20 & (p >= 0.95)),
        "list_p_below_0_95": tier(m & g20 & (p < 0.95)),
        "our_model_yes_20b_no": tier(m & ~g20),
        "our_model_no_20b_yes": tier(~m & g20),
    }


def load(panel: Path, run2: Path, llm20: Path, manifest: Path) -> tuple[list[dict], np.ndarray, np.ndarray]:  # fmt: skip
    # Imported here: these need scikit-learn, which CI does not install.
    from app.core.classify import runtime

    from engine.intent.a17_tau import r1_logits
    from engine.intent.fresh15_eval import load_llm
    from engine.intent.fresh17_eval import THRESHOLDS
    from engine.intent.fresh18_eval import is_empty, says_yes
    from engine.labelling.leakage_ledger import exclusions

    items = json.loads(manifest.read_text(encoding="utf-8"))["items"]
    ids = [r["id"] for r in items]
    code = {"yes": YES, "no": NO}
    cols = []
    for j in JUDGES:
        with (panel / f"{j}.jsonl").open(encoding="utf-8") as f:
            rows = {r["id"]: r for r in map(json.loads, f)}
        cols.append([code.get((rows[i]["text"] or {}).get("needs_action"), NONE) for i in ids])
    llm = load_llm(llm20 / "shards")
    cols.append([NONE if is_empty(llm[i]) else int(says_yes(llm[i])) for i in ids])
    with np.load(run2 / "logits.npz") as z:
        if [str(x) for x in z["ids"]] != ids:
            raise SystemExit("logits are for different items than the manifest")
        p = r1_logits(runtime.load_thresholds(THRESHOLDS), z["pinned"])[1]
    cols.append((p >= 0.5).astype(int).tolist())
    out = exclusions()
    keep = [k for k, r in enumerate(items) if r["sha"] not in out]
    return [items[k] for k in keep], np.array(cols).T[keep], p[keep]


def main() -> None:
    ap = argparse.ArgumentParser()
    for x in ("panel", "run2", "llm20", "out"):
        ap.add_argument(f"--{x}", type=Path, required=True)
    ap.add_argument(
        "--manifest", type=Path, default=Path("reports/labelling/fresh19/manifest.json")
    )
    a = ap.parse_args()
    items, votes, p = load(a.panel, a.run2, a.llm20, a.manifest)
    res: dict = {"raters": RATERS, "blocks": {}, "describe": {}}
    for b in ("N", "S"):
        on = np.array([r["block"].startswith(b) for r in items])
        res["blocks"][b] = analyse(votes[on])
        res["describe"][b] = {"all": describe(votes[on], p[on])}
        for c in ("apparel", "beauty", "food"):
            sel = on & np.array([r["category"] == c for r in items])
            res["describe"][b][c] = describe(votes[sel], p[sel])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
