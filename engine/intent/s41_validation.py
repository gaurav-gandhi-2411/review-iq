"""S41: re-derive everything that was tuned on validation, without the validation reviews that have a training or pilot copy.

    PYTHONPATH=. python -m engine.intent.s41_validation --cache D:/ml-cache --f15-safety <dir with logits.npz> \
        --out reports/intent/s41_rescore/validation.json

REPORT ONLY: nothing here is served and no committed threshold file changes. The copies come from the ledger's `validation_copies`
(2 of 460 scale-val reviews, 22 of 87 safety-val reviews). For each choice the old value is first reproduced from the full validation
set, then derived again without the copies, and every result that used it is recomputed. Sealed scores use the new exclusions throughout,
so a difference here is the effect of the validation copies alone. Early stopping cannot be replayed (per-epoch predictions were never
stored), so `early_stopping` lists every epoch the training loop could have chosen, from the logged scores and exact bounds.
"""

from __future__ import annotations

import argparse
import copy
import json
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from app.core.classify import runtime
from scripts.build_classify_thresholds import build

from engine import scoring as SC
from engine.intent import a17_tau, daily_list, fresh16_eval, fresh17_eval, fresh18_eval, run4_select
from engine.intent import encoder_first_eval as A14
from engine.intent import evaluate as E
from engine.intent import safety_eval as SE
from engine.intent.decide import fit_thresholds, rare_for
from engine.intent.s41_rescore import CORE, EVALS, LEDGER, MANIFEST, R, _use, differences, load
from engine.labelling.scale_report import _nan_to_none
from engine.metrics import macro_f1

SERVED_DIR = R / "run2_cpu/onnx_static_int8_x64"
SERVED_TH = Path("app/core/classify/thresholds_run2_onnx_static_int8_x64.json")
LABELS = R / "labels/labels.json"


def copies() -> tuple[set[str], set[str]]:
    """(scale-val ids, safety-val ids) that have a copy among the seen items."""
    v = set(load(LEDGER)["validation_copies"])
    scale = {i["id"] for i in load(MANIFEST)["items"] if i["sha"] in v}
    safety = {i["id"] for i in load("reports/labelling/safety/split.json")["items"] if i["sha"] in v}  # fmt: skip
    return scale, safety


def recalibrate(pred: dict, gold: dict[str, str], drop: set[str], raw: dict | None = None) -> dict:
    """The pred file as it would have been written without `drop` in validation: new temperature, new thresholds.

    raw[split] = logits. Without them they are recovered from the stored 6-decimal probabilities (log p * T)."""
    cl, t0 = pred["classes"], pred["temperature"] or 1.0
    out = copy.deepcopy(pred)
    z = raw or {s: np.log(np.clip(np.array(v["probs"]), 5e-7, 1)) * t0 for s, v in pred["splits"].items()}  # fmt: skip
    ids = pred["splits"]["val"]["ids"]
    keep = [j for j, i in enumerate(ids) if i not in drop]
    fit = [j for j in keep if ids[j] in gold]
    y = np.array([cl.index(gold[ids[j]]) for j in fit], dtype=np.int64)
    t = SC.fit_temperature(z["val"][fit], y) if len(fit) >= 2 else None
    for s, sel in (("val", keep), ("test", range(len(pred["splits"]["test"]["ids"])))):
        sel = list(sel)
        out["splits"][s] = {
            "ids": [pred["splits"][s]["ids"][j] for j in sel],
            "probs": np.round(runtime.softmax(z[s][sel] / (t or 1.0)), 6).tolist(),
        }
    out["temperature"] = t
    pv = np.array(out["splits"]["val"]["probs"])[[keep.index(j) for j in fit]]
    out["decision"] = {"mode": "threshold", "thresholds": fit_thresholds(y, pv, cl, rare_for(pred["task"]))}  # fmt: skip
    return out


def read_preds(d: Path) -> dict[str, dict]:
    return {p["task"]: p for p in (load(f) for f in sorted(d.glob("pred_*.json")))}


def sealed_eval(preds: dict[str, dict], n_boot: int = 200) -> dict:
    """Accuracy, macro-F1 and the precision-at-coverage points of the core tasks on the corrected sealed set."""
    man = load(MANIFEST)
    preds = {t: copy.deepcopy(preds[t]) for t in CORE}
    E.drop_excluded(preds, man, set(load(LEDGER)["sealed_excluded"]))
    lab = load(LABELS)
    lab = {"classes": {t: lab["classes"][t] for t in CORE}, "labels": lab["labels"]}
    res = _nan_to_none(E.evaluate_all(lab, preds, {i["id"]: i["stratum"] for i in man["items"]}, n_boot))  # fmt: skip
    out = {}
    for t, r in res.items():
        p95 = r["selective"]["conservative_p0.95"]
        out[t] = {k: r[k] for k in ("n", "accuracy", "macro_f1")} | {
            "p95_threshold": p95["threshold"], "p95_coverage": p95.get("coverage"), "p95_precision": p95.get("precision"),
            "rare_threshold": {c: v["threshold"] for c, v in r["decision"]["thresholds_fitted_on_validation"].items()},
        }  # fmt: skip
    return out


def evals(drop: set[str]) -> dict:
    """Every published variant: temperature, thresholds and sealed scores, before and after."""
    gold = load(LABELS)["labels"]["val"]
    with Pool(4) as pool:
        return dict(pool.starmap(one_eval, [(n, gold, drop) for n in EVALS], chunksize=1))


def one_eval(name: str, gold: dict, drop: set[str]) -> tuple[str, dict]:
    p0 = {t: p for t, p in read_preds(EVALS[name]).items() if t in CORE}
    same = {t: recalibrate(p0[t], gold[t], set()) for t in CORE}
    p1 = {t: recalibrate(p0[t], gold[t], drop) for t in CORE}
    return name, {
            "temperature": {t: [p0[t]["temperature"], p1[t]["temperature"]] for t in CORE},
            "temperature_refit_check": max(abs(same[t]["temperature"] - p0[t]["temperature"]) for t in CORE),  # fmt: skip
            "old": sealed_eval(p0), "new": sealed_eval(p1),
        }  # fmt: skip


def thresholds_doc(preds: dict[str, dict], drop: set[str], name: str) -> runtime.Thresholds:
    """The serving thresholds file that `scripts/build_classify_thresholds.py` would write from these pred files."""
    with tempfile.TemporaryDirectory() as d:
        for t, p in preds.items():
            (Path(d) / f"pred_{t}.json").write_text(json.dumps(p), encoding="utf-8")
        doc = build(Path(d), LABELS, None, name)
        (Path(d) / "th.json").write_text(json.dumps(doc), encoding="utf-8")
        return runtime.load_thresholds(Path(d) / "th.json")


def th_summary(th: runtime.Thresholds) -> dict:
    return {t: {"temperature": s.temperature, "abstain_below": s.abstain_below, "rare": {c: v["threshold"] for c, v in s.rare.items()}} for t, s in th.tasks.items()}  # fmt: skip


def f15_and_safety(th: runtime.Thresholds, ids: list[str], logits: np.ndarray, cache: Path) -> dict:
    """Routing recalls of Amendment 14 (safety groups) and Amendment 15 (fresh15) for one thresholds file."""
    from app.core.classify import encoder_first as EF

    dec = dict(zip(ids, fresh16_eval.decide_all(th, logits), strict=True))
    route = {i: bool(EF.route_r1(d).route) for i, d in dec.items()}
    ctx = SE.load_context("reports/labelling/safety/labels.jsonl", str(cache / "s23/safety_items.jsonl"), str(LEDGER))  # fmt: skip
    keep = [i for i in ctx["test_ids"] if ctx["urgency"][i] is not None and ctx["shas"][i] not in ctx["excluded"]]  # fmt: skip
    pos = [i for i in keep if ctx["urgency"][i] == "high"]
    f15 = [i for i in ids if i.startswith("fresh15")]
    return {"routes": route, "safety_urgent_routed": [sum(route[i] for i in pos), len(pos)], "fresh15_routed": [sum(route[i] for i in f15), len(f15)]}  # fmt: skip


def f1_change(n: dict[str, int], own: str, task_f1: float) -> tuple[float, float]:
    """(lowest, highest) possible change of a task's macro-F1 when one validation review with gold class `own` is removed.

    F1 of a class = 2k/(n+m) with n gold items, m predicted, k correct. If the review was predicted correctly only its own class changes
    (down); if not, its own class and the wrongly predicted class can only rise. Every (k, m) that fits the logged macro-F1 is tried."""
    used = [c for c in n if n[c]]
    floor = len(used) * (task_f1 - 0.01) - (len(used) - 1)  # the other classes are at most 1 each
    low, own_up, other_up = 0.0, 0.0, 0.0
    for c in used:
        for size in {n[c], n[c] - 1} - {0}:  # n - 1: after the first removal
            k, m = np.meshgrid(np.arange(size + 1), np.arange(sum(n.values()) + 1), indexing="ij")
            f = 2 * k / np.maximum(size + m, 1)
            ok = (m >= k) & (m - k <= sum(n.values()) - size) & (f >= floor)
            if c == own:
                hit, miss = ok & (k >= 1), ok & (k < size)
                low = min(low, float((2 * (k - 1) / np.maximum(size + m - 2, 1) - f)[hit].min(initial=0)))  # fmt: skip
                own_up = max(own_up, float((2 * k / np.maximum(size + m - 1, 1) - f)[miss].max(initial=0)))  # fmt: skip
            else:
                fp = ok & (m > k)
                other_up = max(other_up, float((2 * k / np.maximum(size + m - 1, 1) - f)[fp].max(initial=0)))  # fmt: skip
    return low / len(used), (own_up + other_up) / len(used)


def paths(
    old: list[float], low: list[float], high: list[float], patience: int
) -> set[tuple[int, bool]]:
    """Every (chosen epoch, would training go on past the last logged epoch) that the training loop could reach within the bounds."""
    states, out = {(0, 0)}, set()  # (best epoch index, epochs without improvement)
    for e in range(1, len(old)):
        nxt = set()
        for best, bad in states:
            if old[e] + high[e] > old[best] + low[best]:
                nxt.add((e, 0))
            if old[e] + low[e] <= old[best] + high[best]:
                (out.add((best + 1, False)) if bad + 1 >= patience else nxt.add((best, bad + 1)))
        states = nxt
    return out | {(best + 1, True) for best, _ in states}


def early_stopping(drop: set[str], cache: Path) -> dict:
    """Could removing the copies have picked another epoch? Exact for the kept epoch (its predictions are stored), bounded for the rest."""
    runs = {r: R / r for r in ("run2", "run2_local", "run3")}
    runs |= {f"seed_{a}{s}": cache / f"s23/seeds/{a}{s}/out" for a in "AB" for s in range(42, 47)}
    runs |= {f"run4_{x}": cache / "s31/run4_out/out" / x for x in ("H128", "HT128")}
    with Pool(4) as pool:
        return dict(pool.starmap(one_run, [(n, d, drop) for n, d in runs.items()], chunksize=1))


def one_run(name: str, d: Path, drop: set[str]) -> tuple[str, dict]:
    lab, h, preds = load(LABELS), load(d / "epoch_log.json"), read_preds(d)
    gold, tasks = lab["labels"]["val"], list(h[0]["val_macro_f1_by_task"])
    old = [x["val_mean_macro_f1"] for x in h]
    best = int(np.argmax(old))

    def score(skip: set[str]) -> float:
        f = []
        for t in tasks:
            v, cl = preds[t]["splits"]["val"], preds[t]["classes"]
            use = [j for j, i in enumerate(v["ids"]) if i in gold[t] and i not in skip]
            y = np.array([cl.index(gold[t][v["ids"][j]]) for j in use])
            f.append(macro_f1(y, np.array(v["probs"])[use].argmax(1)))
        return float(np.mean(f))

    size = {t: {c: sum(g == c for g in gold[t].values()) for c in lab["classes"][t]} for t in CORE}
    low, high = [], []
    for x in h:
        ch = [f1_change(size[t], gold[t][i], x["val_macro_f1_by_task"][t]) for t in CORE for i in drop if i in gold[t]]  # fmt: skip
        low.append(sum(v[0] for v in ch) / len(tasks) - 5e-5)  # the log is rounded to 4 decimals
        high.append(sum(v[1] for v in ch) / len(tasks) + 5e-5)
    full, new = score(set()), score(drop)
    low[best] = high[best] = new - full
    reach = paths(old, low, high, 3)
    return name, {
        "chosen_epoch": best + 1, "score_logged": old[best], "score_from_stored_predictions": round(full, 4), "score_without_copies": round(new, 4),
        "margin_to_next_best": round(old[best] - max(v for e, v in enumerate(old) if e != best), 4),
        "largest_possible_gain_of_another_epoch": round(max(v for e, v in enumerate(high) if e != best), 4),
        "possible_choices": [{"epoch": e, "training_would_have_gone_on": more} for e, more in sorted(reach)],
        "choice_cannot_change": reach == paths(old, [0.0] * len(old), [0.0] * len(old), 3),
    }  # fmt: skip


def safety_point(drop_scale: set[str], drop_safety: set[str], cache: Path) -> dict:
    """Operating point S (threshold on p(high) from safety validation) and D (from scale validation), for the published runs."""
    ctx = SE.load_context("reports/labelling/safety/labels.jsonl", str(cache / "s23/safety_items.jsonl"), str(LEDGER))  # fmt: skip
    pub = load(R / "run3/safety_eval.json")
    where = {n: R / n for n in ("run2", "run2_local", "run3")} | {n: R / "run3_cpu" / n[5:] for n in pub["runs"] if n.startswith("run3_")}  # fmt: skip
    res = {}
    for which in ("old", "new"):
        preds = {}
        for n, d in where.items():
            p = SE.load_pred(d / "safety_pred.json")
            u = load(d / "pred_urgency.json")
            q = recalibrate(u, load(LABELS)["labels"]["val"]["urgency"], drop_scale if which == "new" else set())  # fmt: skip
            if "D_threshold_on_base_val" in pub["runs"][n] and pub["runs"][n]["D_threshold_on_base_val"] is not None:  # fmt: skip
                p["decision_threshold"] = q["decision"]["thresholds"]["high"]["threshold"] if which == "new" else pub["runs"][n]["D_threshold_on_base_val"]  # fmt: skip
            if which == "new":
                hi = p["classes"].index("high")
                for s in ("val", "test"):
                    z = (
                        np.log(np.clip(np.array(p["splits"][s]["probs"]), 5e-7, 1))
                        * p["temperature"]
                    )
                    p["p_high"][s] = np.round(runtime.softmax(z / q["temperature"]), 6)[:, hi]
                keep = [j for j, i in enumerate(p["splits"]["val"]["ids"]) if i not in drop_safety]
                p["splits"]["val"] = {"ids": [p["splits"]["val"]["ids"][j] for j in keep], "probs": []}  # fmt: skip
                p["p_high"]["val"] = p["p_high"]["val"][keep]
            preds[n] = p
        res[which] = json.loads(json.dumps(SE.evaluate(preds, "run2", ctx["urgency"], ctx["shas"], ctx["groups"], ctx["excluded"], 1000)))  # fmt: skip
    # Two counts were added to the published file by the command line around SE.evaluate, not by SE.evaluate.
    cli = {
        "independent_positive_groups_before_ledger_exclusions",
        "nominal_positive_items_before_ledger_exclusions",
    }
    diff = differences({k: v for k, v in pub.items() if k not in cli}, res["old"])
    return {"reproduces": not diff, "not_reproduced": diff[:20], **res}


def fresh_results(th: runtime.Thresholds, tau: float, cache: Path) -> dict:
    """Amendments 16 (served arm), 17 and 18, scored by their own code."""
    out = {}
    for n, mod, lgz, llm in (
        ("fresh17", fresh17_eval, "s31/p7/fresh17_run2_pinned.npz", "s31/llm_a17_out"),
        ("fresh18", fresh18_eval, "s33/fresh18_run2_pinned.npz", "s33/llm20_f18_out"),
    ):
        items = load(f"reports/labelling/{n}/manifest.json")["items"]
        lab, z = load(R / f"labels_{n}/{n}_labels.json"), np.load(cache / lgz)
        assert [str(x) for x in z["ids"]] == [r["id"] for r in items]
        rows = fresh16_eval.load_llm(next((cache / llm).rglob("shards")))
        args = (items, lab, th, z["logits"], tau, rows) if n == "fresh17" else (items, lab, z["logits"], th, tau, rows, {})  # fmt: skip
        r1, rp = fresh17_eval.routes(th, z["logits"], tau)
        out[n] = {"result": json.loads(json.dumps(mod.evaluate(*args))), "r1": r1, "r1_plus": rp}
    return out


def tau_choice(th: runtime.Thresholds, preds: dict, drop: set[str], cache: Path) -> dict:
    with tempfile.TemporaryDirectory() as d:
        for t in ("needs_action", "urgency"):
            (Path(d) / f"pred_{t}.json").write_text(json.dumps(preds[t]), encoding="utf-8")
        a17_tau.PRED = Path(d)
        ids, route, p = a17_tau.r1_val(th)
        a17_tau.PRED = SERVED_DIR
    lab = load(LABELS)["labels"]["val"]["needs_action"]
    lab16 = load(R / "labels_fresh16/train16_labels.json")["labels"]["needs_action"]
    z = np.load(cache / "s31/run2_val16_out/out/logits.npz")
    r16, p16 = a17_tau.r1_logits(th, z["pinned"])
    gold = [lab.get(i) == "yes" for i in ids] + [lab16.get(str(i)) == "yes" for i in z["ids"]]
    in_v = np.array([True] * len(ids) + [False] * len(p16))
    return a17_tau.choose(np.array(gold), np.concatenate([route, r16]), np.concatenate([p, p16]), in_v)  # fmt: skip


def daily_tau(th: runtime.Thresholds, preds: dict, cache: Path) -> dict:
    """The S40 list threshold, by `daily_list.choose` with the committed cell shares."""
    pub = load(R / "daily_list/tau.json")
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(daily_list.TOKENIZER))
    text = {r["id"]: r for r in daily_list._jsonl(cache / "review-intent/scale.jsonl")}
    lab = load(LABELS)["labels"]["val"]["needs_action"]
    sp = preds["needs_action"]["splits"]["val"]
    yes = preds["needs_action"]["classes"].index("yes")
    v = [(i, p[yes]) for i, p in zip(sp["ids"], sp["probs"], strict=True) if i in lab and text[i]["stratum"] in daily_list.CATEGORIES]  # fmt: skip
    cell = lambda t: daily_list.cell_of(t, len(tok.encode(t).ids))  # noqa: E731
    s4 = [(p, lab[i] == "yes", cell(text[i]["text"])) for i, p in v if text[i]["stars"] >= 4]
    man = {r["id"]: r for r in load("reports/labelling/train16/manifest.json")["items"]}
    t16 = {r["id"]: r["text"] for r in daily_list._jsonl(cache / "s31/ds_run2_val16/items.jsonl")}
    lab16 = load(R / "labels_fresh16/train16_labels.json")["labels"]["needs_action"]
    z = np.load(cache / "s31/run2_val16_out/out/logits.npz")
    _, p16 = a17_tau.r1_logits(th, z["pinned"])
    for i, p in zip([str(x) for x in z["ids"]], p16, strict=True):
        if man[i]["stars"] >= 4 and lab16.get(i) in ("yes", "no"):
            s4.append((float(p), lab16[i] == "yes", daily_list.cell_of(t16[i], man[i]["ntok"])))
    w = daily_list.cell_weights([c for _, _, c in s4], pub["cell_shares"])
    res = daily_list.choose(
        (np.array([p for _, p in v]), np.array([lab[i] == "yes" for i, _ in v])),
        (np.array([p for p, _, _ in s4]), np.array([g for _, g, _ in s4]), w),
    )
    return {k: res[k] for k in ("tau", "reachable_on_validation", "at_tau")}


def run4(drop: set[str], cache: Path) -> dict:
    """Amendment 16: the arm choice on validation, then the sealed verdict with re-derived run-4 and run-2 thresholds."""
    root, lab16 = cache / "s31/run4_out/out", load(R / "labels_fresh16/train16_labels.json")
    lab = load(LABELS)
    out: dict = {}
    for which, d in (("old", set()), ("new", drop)):
        arms = {}
        for arm in ("H128", "HT128"):
            with tempfile.TemporaryDirectory() as tmp:
                p = read_preds(root / arm)
                z = {s: np.load(root / arm / f"logits_{s}.npz") for s in ("val", "test")}
                keep = [j for j, i in enumerate(p["needs_action"]["splits"]["val"]["ids"]) if i not in d]  # fmt: skip
                for t in CORE:
                    q = recalibrate(p[t], lab["labels"]["val"][t], d, {s: z[s][t] for s in z})
                    (Path(tmp) / f"pred_{t}.json").write_text(json.dumps(q), encoding="utf-8")
                np.savez(Path(tmp) / "logits_val.npz", **{t: z["val"][t][keep] for t in CORE})
                for f in ("extra_val_targeted_logits.npz", "extra_val_targeted_ids.json"):
                    (Path(tmp) / f).write_bytes((root / arm / f).read_bytes())
                old = load(root / "selection.json")["arms"][arm]
                arms[arm] = {"max_len": old["max_len"], "truncation": old["truncation"], **run4_select.arm_scores(Path(tmp), lab, lab16)}  # fmt: skip
        out[f"selection_{which}"] = run4_select.select(arms)
    out["selection_reproduces"] = not differences(load(root / "selection.json"), json.loads(json.dumps(out["selection_old"])))  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--f15-safety", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    _use(LEDGER)
    scale, safety = copies()
    gold = load(LABELS)["labels"]["val"]
    p_old = {t: p for t, p in read_preds(SERVED_DIR).items() if t in CORE}
    z = np.load(a.cache / "s30/onnx/logits_m1_pinned.npz")
    raw = {t: {s: z[f"{s}/b1/{t}"] for s in ("val", "test")} for t in CORE}
    p_same = {t: recalibrate(p_old[t], gold[t], set(), raw[t]) for t in CORE}
    p_new = {t: recalibrate(p_old[t], gold[t], scale, raw[t]) for t in CORE}
    th_old, th_same, th_new = runtime.load_thresholds(SERVED_TH), thresholds_doc(p_same, set(), "check"), thresholds_doc(p_new, scale, "s41")  # fmt: skip
    tau_old, tau_new = tau_choice(th_old, p_old, set(), a.cache), tau_choice(th_new, p_new, scale, a.cache)  # fmt: skip
    zf = np.load(a.f15_safety / "logits.npz")
    ids = [str(x) for x in zf["ids"]]
    f_old, f_new = (f15_and_safety(t, ids, zf["pinned"], a.cache) for t in (th_old, th_new))
    r_old, r_new = fresh_results(th_old, tau_old["tau"], a.cache), fresh_results(th_new, tau_new["tau"], a.cache)  # fmt: skip
    A14.PRED = SERVED_DIR
    a14_old = A14.sealed_part(th_old)
    with tempfile.TemporaryDirectory() as d:
        for t in CORE:
            (Path(d) / f"pred_{t}.json").write_text(json.dumps(p_new[t]), encoding="utf-8")
        A14.PRED = Path(d)
        a14_new = A14.sealed_part(th_new)
    moved = lambda x, y: int(sum(x[i] != y[i] for i in x))  # noqa: E731
    doc = {
        "removed": {"scale_val": sorted(scale), "safety_val": sorted(safety)},
        "served": {
            "reproduces": th_summary(th_same) == th_summary(th_old), "old": th_summary(th_old), "new": th_summary(th_new),
            "amendment14_sealed": {"old": a14_old, "new": a14_new},
            "amendment14_safety": {"old": f_old["safety_urgent_routed"], "new": f_new["safety_urgent_routed"]},
            "amendment15_fresh15": {"old_routed": f_old["fresh15_routed"], "new_routed": f_new["fresh15_routed"], "reviews_routed_differently": moved(f_old["routes"], f_new["routes"]), "changed": {i: [f_old["routes"][i], f_new["routes"][i]] for i in ids if f_old["routes"][i] != f_new["routes"][i]}},
        },
        "routing_floor_tau_a17": {"published": load(R / "a17/tau.json")["tau"], "old": tau_old, "new": tau_new},
        "daily_list_tau_s40": {"published": load(R / "daily_list/tau.json")["tau"], "old": daily_tau(th_old, p_old, a.cache), "new": daily_tau(th_new, p_new, a.cache)},
        "fresh": {n: {"old": r_old[n]["result"], "new": r_new[n]["result"], "r1_routed_differently": int((r_old[n]["r1"] != r_new[n]["r1"]).sum()), "r1_plus_routed_differently": int((r_old[n]["r1_plus"] != r_new[n]["r1_plus"]).sum())} for n in r_old},
        "run4_a16": run4(scale, a.cache),
        "safety_operating_point": safety_point(scale, safety, a.cache),
        "variants": evals(scale),
        "early_stopping": early_stopping(scale, a.cache),
    }  # fmt: skip
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(_nan_to_none(doc), indent=1) + "\n", encoding="utf-8")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
