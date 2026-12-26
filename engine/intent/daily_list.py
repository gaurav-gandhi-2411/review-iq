"""Daily problem list: choose a strict needs_action threshold on validation, then measure it once on stored predictions.

    PYTHONPATH=. python -m engine.intent.daily_list select --out reports/intent/daily_list/tau.json
    PYTHONPATH=. python -m engine.intent.daily_list measure --tau-file reports/intent/daily_list/tau.json --out reports/intent/daily_list/result.json

Rule and verdict: docs/specs/s40-daily-list-precision.md (registered before either command was run). `select` reads validation data only.
Ids and numbers only in the outputs; review text stays on the private disk.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
from app.core.classify import runtime

from engine.intent.a17_tau import r1_logits, r1_val
from engine.intent.fresh15_eval import load_llm, rate
from engine.labelling.fresh16_sample import CATEGORIES, LEXICON, LONG_TOKENS

THRESHOLDS = Path("app/core/classify/thresholds_run2_onnx_static_int8_x64.json")
CACHE = Path("D:/ml-cache")
TOKENIZER = CACHE / "s25/classify_artifacts_onnx/hf/tokenizer.json"
GRID = [round(0.10 + 0.01 * k, 2) for k in range(90)]  # 0.10 ... 0.99
PRECISION_MIN = 0.80
STABLE_STEPS = 2  # the rule must also hold at the next two grid values
MIN_LISTED = 10
RECALL_MIN = {"overall": 0.60, "stars_4_5": 0.50}
SHARE_SAMPLE = 5000
SEED = 42


def cell_of(text: str, ntok: int) -> str:
    return (
        f"{'word' if LEXICON.search(text) else 'plain'}_{'long' if ntok > LONG_TOKENS else 'short'}"
    )


def precision_recall(listed: np.ndarray, gold: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """Weighted precision and recall; precision is 0 when nothing is listed."""
    tp = float(w[listed & gold].sum())
    n_listed, n_gold = float(w[listed].sum()), float(w[gold].sum())
    return (tp / n_listed if n_listed else 0.0), (tp / n_gold if n_gold else 0.0)


def cell_weights(cells: list[str], shares: dict[str, float]) -> np.ndarray:
    n = {c: cells.count(c) for c in set(cells)}
    missing = [c for c, s in shares.items() if s > 0 and c not in n]
    if missing:
        raise ValueError(f"no validation item in cells {missing}")
    return np.array([shares.get(c, 0.0) / n[c] for c in cells])


def choose(
    overall: tuple[np.ndarray, np.ndarray], s4: tuple[np.ndarray, np.ndarray, np.ndarray]
) -> dict:
    """overall = (p, gold) on V; s4 = (p, gold, weight) on V+T. Applies the registered rule."""
    p_o, g_o = overall
    p_s, g_s, w_s = s4
    rows = []
    for tau in GRID:
        lo, ls = p_o >= tau, p_s >= tau
        po, ro = precision_recall(lo, g_o, np.ones(len(p_o)))
        ps, rs = precision_recall(ls, g_s, w_s)
        rows.append({"tau": tau, "precision_overall": round(po, 4), "recall_overall": round(ro, 4), "listed_overall": int(lo.sum()),
                     "precision_s4": round(ps, 4), "recall_s4": round(rs, 4), "listed_s4": int(ls.sum()),
                     "ok": po >= PRECISION_MIN and ps >= PRECISION_MIN})  # fmt: skip
    for k, r in enumerate(rows):
        window = rows[k : k + 1 + STABLE_STEPS]
        if all(x["ok"] for x in window) and min(r["listed_overall"], r["listed_s4"]) >= MIN_LISTED:
            return {"tau": r["tau"], "reachable_on_validation": True, "at_tau": r, "grid": rows}
    useful = [r for r in rows if r["recall_s4"] >= RECALL_MIN["stars_4_5"]]
    best = max(useful, key=lambda r: r["precision_s4"])
    return {"tau": best["tau"], "reachable_on_validation": False, "at_tau": best, "grid": rows}


def measure_set(p: np.ndarray, gold: list[str | None], tau: float) -> dict:
    """gold = 'yes' / 'no' / None (no consensus)."""
    listed = p >= tau
    yes = np.array([g == "yes" for g in gold])
    known = np.array([g is not None for g in gold])
    tp = int((listed & yes).sum())
    size = rate(int(listed.sum()), len(p))
    return {
        "n": len(p),
        "gold_yes": int(yes.sum()),
        "no_consensus": int((~known).sum()),
        "precision": rate(tp, int((listed & known).sum())),
        "precision_no_consensus_as_wrong": rate(tp, int(listed.sum())),
        "recall": rate(tp, int(yes.sum())),
        "listed": int(listed.sum()),
        "list_per_1000": None if size["rate"] is None else round(1000 * listed.mean(), 1),
        "list_per_1000_wilson95": [round(1000 * x, 1) for x in size["wilson95"]],
    }


def hindsight(p: np.ndarray, gold: list[str | None]) -> dict:
    """Descriptive only: the curve on the grid, and the best recall ANY threshold (not only grid ones) reaches at precision >= 0.80."""
    curve = []
    for tau in GRID:
        m = measure_set(p, gold, tau)
        curve.append({"tau": tau, "precision": m["precision"]["rate"], "recall": m["recall"]["rate"], "listed": m["listed"]})  # fmt: skip
    best = None
    for tau in np.unique(p):
        m = measure_set(p, gold, float(tau))
        if (m["precision"]["rate"] or 0) >= PRECISION_MIN and (best is None or m["recall"]["k"] > best["recall"]["k"]):  # fmt: skip
            best = {"tau": round(float(tau), 6), "precision": m["precision"], "recall": m["recall"], "listed": m["listed"]}  # fmt: skip
    return {
        "best_at_precision_0_80": best,
        "curve": curve,
    }


def verdict(overall: dict, s4: dict) -> dict:
    prec = [overall["precision"], s4["precision"]]
    point = all(x["rate"] is not None and x["rate"] >= PRECISION_MIN for x in prec)
    useful = (overall["recall"]["rate"] >= RECALL_MIN["overall"]) and (s4["recall"]["rate"] >= RECALL_MIN["stars_4_5"])  # fmt: skip
    firm = point and all(x["wilson95"][0] >= PRECISION_MIN for x in prec)
    return {
        "PASS": bool(point and useful),
        "firm": bool(firm and useful),
        "precision_ok": bool(point),
        "recall_useful": bool(useful),
    }


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def corpus_shares(corpus: Path, flipkart: Path) -> dict[str, float]:
    """Share of each cell among 4-5 star reviews, averaged over the three English categories."""
    from tokenizers import Tokenizer

    from engine.labelling.pilot_sample import LIMITS, clean, load_all

    tok = Tokenizer.from_file(str(TOKENIZER))
    frames = load_all(corpus, flipkart)  # the loader reads it; its rows are not used
    out: dict[str, float] = {}
    for cat in CATEGORIES:
        df = frames[cat]
        df = df[(df.stars >= 4) & df.text.map(lambda t: isinstance(t, str))]
        df = df.iloc[random.Random(SEED).sample(range(len(df)), 2 * SHARE_SAMPLE)]
        lo, hi = LIMITS[cat]
        texts = [t for t in map(clean, df.text) if lo <= len(t) <= hi][:SHARE_SAMPLE]
        for t, e in zip(texts, tok.encode_batch(texts), strict=True):
            c = cell_of(t, len(e.ids))
            out[c] = out.get(c, 0.0) + 1 / (len(texts) * len(CATEGORIES))
    return out


def select(out: Path, flipkart: Path) -> dict:
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(TOKENIZER))
    th = runtime.load_thresholds(THRESHOLDS)
    text = {r["id"]: r for r in _jsonl(CACHE / "review-intent/scale.jsonl")}
    lab_v = json.loads(Path("reports/intent/labels/labels.json").read_text(encoding="utf-8"))["labels"]["val"]["needs_action"]  # fmt: skip
    v_ids, _, v_p = r1_val(th)
    v = [(i, float(p)) for i, p in zip(v_ids, v_p, strict=True) if i in lab_v and text[i]["stratum"] in CATEGORIES]  # fmt: skip
    t_items = {r["id"]: r for r in json.loads(Path("reports/labelling/train16/manifest.json").read_text(encoding="utf-8"))["items"]}  # fmt: skip
    t_text = {r["id"]: r["text"] for r in _jsonl(CACHE / "s31/ds_run2_val16/items.jsonl")}
    lab_t = json.loads(Path("reports/intent/labels_fresh16/train16_labels.json").read_text(encoding="utf-8"))["labels"]["needs_action"]  # fmt: skip
    z = np.load(CACHE / "s31/run2_val16_out/out/logits.npz")
    _, t_p = r1_logits(th, z["pinned"])
    s4: list[tuple[float, bool, str]] = []
    for i, p in v:
        if text[i]["stars"] >= 4:
            s4.append((p, lab_v[i] == "yes", cell_of(text[i]["text"], len(tok.encode(text[i]["text"]).ids))))  # fmt: skip
    n_v_s4 = len(s4)
    for i, p in zip([str(x) for x in z["ids"]], t_p, strict=True):
        if t_items[i]["stars"] >= 4 and lab_t.get(i) in ("yes", "no"):
            s4.append((float(p), lab_t[i] == "yes", cell_of(t_text[i], t_items[i]["ntok"])))
    shares = corpus_shares(CACHE / "review-corpus", flipkart)
    cells = [c for _, _, c in s4]
    res = choose(
        (np.array([p for _, p in v]), np.array([lab_v[i] == "yes" for i, _ in v])),
        (np.array([p for p, _, _ in s4]), np.array([g for _, g, _ in s4]), cell_weights(cells, shares)),
    )  # fmt: skip
    info = {
        "spec": "docs/specs/s40-daily-list-precision.md", "thresholds_sha256": th.sha256,
        "n_V": len(v), "n_V_yes": sum(lab_v[i] == "yes" for i, _ in v), "n_s4_from_V": n_v_s4, "n_s4": len(s4),
        "n_s4_yes": sum(g for _, g, _ in s4), "cell_shares": {k: round(x, 4) for k, x in sorted(shares.items())},
        "cell_items": {c: cells.count(c) for c in sorted(set(cells))},
        "cell_yes": {c: sum(g for _, g, x in s4 if x == c) for c in sorted(set(cells))},
    }  # fmt: skip
    res = {**info, **res}
    _write(out, res)
    return res


def _llm_yes(rows: dict[str, dict], i: str) -> bool:
    ans = (rows.get(i) or {}).get("ans")
    return bool(ans and ans.get("needs_action", {}).get("label") == "yes")


def measure(tau_file: Path, out: Path) -> dict:
    tau = float(json.loads(tau_file.read_text(encoding="utf-8"))["tau"])
    th = runtime.load_thresholds(THRESHOLDS)
    data = {}
    for name, npz, llm in (
        ("fresh17", CACHE / "s31/p7/fresh17_run2_pinned.npz", CACHE / "s31/llm_a17_out"),
        ("fresh18", CACHE / "s33/fresh18_run2_pinned.npz", CACHE / "s33/llm20_f18_out"),
    ):
        items = json.loads(Path(f"reports/labelling/{name}/manifest.json").read_text(encoding="utf-8"))["items"]  # fmt: skip
        lab = json.loads(Path(f"reports/intent/labels_{name}/{name}_labels.json").read_text(encoding="utf-8"))["labels"]["needs_action"]  # fmt: skip
        z = np.load(npz)
        if [str(x) for x in z["ids"]] != [r["id"] for r in items]:
            raise SystemExit(f"{name}: logits are for different items than the manifest")
        _, p = r1_logits(th, z["logits"])
        shards = next(iter(llm.rglob("shards")), llm)
        data[name] = (items, [lab.get(r["id"]) for r in items], p, load_llm(shards))
    sets = {
        "overall_fresh17_A": ("fresh17", lambda r: r["block"] == "A"),
        "stars_4_5_fresh18": ("fresh18", lambda r: True),
        "stars_4_5_fresh17_replicate": ("fresh17", lambda r: r["stars"] is not None and r["stars"] >= 4),
    }  # fmt: skip
    res: dict = {
        "spec": "docs/specs/s40-daily-list-precision.md",
        "thresholds_sha256": th.sha256,
        "tau": tau,
        "sets": {},
        "report_only": {},
    }
    for key, (name, pick) in sets.items():
        items, gold, p, llm = data[name]
        ix = [k for k, r in enumerate(items) if pick(r)]
        g, q = [gold[k] for k in ix], p[ix]
        res["sets"][key] = measure_set(q, g, tau)
        extra: dict = {"hindsight": hindsight(q, g), "by_category": {}}
        for cat in CATEGORIES:
            cx = [j for j, k in enumerate(ix) if items[k]["category"] == cat]
            extra["by_category"][cat] = measure_set(q[cx], [g[j] for j in cx], tau)
        if (
            key != "stars_4_5_fresh17_replicate"
        ):  # the 20b rows cover fresh17 Block A and all of fresh18
            missing = sum(items[k]["id"] not in llm for k in ix)
            yes20 = np.array([_llm_yes(llm, items[k]["id"]) for k in ix])
            extra["llm20_rows_missing"] = missing
            extra["llm20_alone"] = measure_set(yes20.astype(float), g, 0.5)
            extra["listed_and_llm20_yes"] = measure_set((yes20 & (q >= tau)).astype(float), g, 0.5)
            # Added AFTER the result was seen: exploratory, never part of the verdict.
            extra["exploratory_both_models"] = {
                str(t): measure_set((yes20 & (q >= t)).astype(float), g, 0.5)
                for t in (0.3, 0.5, 0.7)
            }
        res["report_only"][key] = extra
    res["verdict"] = verdict(res["sets"]["overall_fresh17_A"], res["sets"]["stars_4_5_fresh18"])
    _write(out, res)
    return res


def _write(out: Path, res: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--flipkart", type=Path, default="data/processed/vernacular_subset.jsonl")
    m = sub.add_parser("measure")
    m.add_argument("--tau-file", type=Path, required=True)
    m.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "select":
        res = select(a.out, a.flipkart)
        print(json.dumps({k: res[k] for k in ("tau", "reachable_on_validation", "at_tau")}))
    else:
        res = measure(a.tau_file, a.out)
        print(json.dumps({"verdict": res["verdict"], "sets": res["sets"]}))


if __name__ == "__main__":
    main()
