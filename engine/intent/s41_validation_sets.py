"""S41, second half of the validation re-derivation: the published verdicts that sit on top of a validation choice.

    PYTHONPATH=. python -m engine.intent.s41_validation_sets --cache D:/ml-cache --f15-safety <dir with logits.npz> \
        --out reports/intent/s41_rescore/validation_sets.json

REPORT ONLY, like `s41_validation` (which does the thresholds themselves). For each verdict: `old` uses the published thresholds and must
equal the published file, `new` uses thresholds derived without the validation copies. Sealed exclusions are the corrected ones in both.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from app.core.classify import runtime

from engine.intent import daily_list, fresh16_eval, seeds
from engine.intent import encoder_first_eval as A14
from engine.intent import safety_eval as SE
from engine.intent.s41_rescore import CORE, LEDGER, R, _use, differences, ledgers, load, seed_module
from engine.intent.s41_validation import (  # fmt: skip
    LABELS,
    SERVED_DIR,
    SERVED_TH,
    copies,
    f15_and_safety,
    read_preds,
    recalibrate,
    thresholds_doc,
)

LAPTOP_DIR = R / "run2_cpu/onnx_static_int8"
LAPTOP_TH = Path("app/core/classify/thresholds_run2_onnx_static_int8.json")


def refit(d: Path, drop: set[str], raw: dict | None = None) -> tuple[runtime.Thresholds, dict]:
    gold = load(LABELS)["labels"]["val"]
    p = {t: recalibrate(q, gold[t], drop, raw and raw[t]) for t, q in read_preds(d).items() if t in CORE}  # fmt: skip
    return thresholds_doc(p, drop, "s41"), p


def served_refit(drop: set[str], cache: Path) -> tuple[runtime.Thresholds, dict]:
    z = np.load(cache / "s30/onnx/logits_m1_pinned.npz")
    return refit(SERVED_DIR, drop, {t: {s: z[f"{s}/b1/{t}"] for s in ("val", "test")} for t in CORE})  # fmt: skip


def amendment14_laptop(cache: Path, f15: Path, tmp: Path) -> dict:
    """The registered Amendment 14 run, and what its thresholds route on the fresh15 and safety reviews (production logits)."""
    scale, _ = copies()
    out: dict = {}
    z = np.load(f15 / "logits.npz")
    ids, routes = [str(x) for x in z["ids"]], {}
    for which in ("old", "new"):
        th, d = runtime.load_thresholds(LAPTOP_TH), LAPTOP_DIR
        if which == "new":
            th, p = refit(LAPTOP_DIR, scale)
            d = tmp
            for t in CORE:
                (tmp / f"pred_{t}.json").write_text(json.dumps(p[t]), encoding="utf-8")
        A14.PRED = d
        s = A14.sealed_part(th)
        r = f15_and_safety(th, ids, z["pinned"], cache)
        routes[which] = r.pop("routes")
        out[which] = {"urgency_high_threshold": th.tasks["urgency"].rare["high"]["threshold"], "routed": s["R1"]["routed"], "C3": s["C3_needs_action_yes"]["routing_recall_R1"], **r}  # fmt: skip
    out["fresh15_and_safety_routed_differently"] = sum(routes["old"][i] != routes["new"][i] for i in ids)  # fmt: skip
    return out


def amendment16(cache: Path) -> dict:
    """Run 4 against run 2 on fresh16, both with re-derived thresholds."""
    scale, _ = copies()
    final = cache / "s31/run4_out/out/final_H128"
    items = fresh16_eval.load_items(Path("reports/labelling/fresh16/manifest.json"))
    lab = load(R / "labels_fresh16/fresh16_labels.json")
    z4, z2 = np.load(final / "fresh16_run4.npz"), np.load(cache / "s31/p7/fresh16_run2_pinned.npz")
    rows = fresh16_eval.load_llm(next((cache / "s31/llm_a_out").rglob("shards")))
    pub, out = load(R / "fresh16/result.json"), {}
    for which in ("old", "new"):
        t4, t2 = runtime.load_thresholds(final / "thresholds_run4.json"), runtime.load_thresholds(SERVED_TH)  # fmt: skip
        if which == "new":
            t4, t2 = refit(final / "pred", scale)[0], served_refit(scale, cache)[0]
        res = fresh16_eval.evaluate(items, lab, t4, z4["logits"], t2, z2["logits"], rows)
        out[which] = json.loads(json.dumps(res, default=str))
    diff = differences({k: v for k, v in pub.items() if k in out["old"]}, out["old"])
    return {"reproduces": not diff, "not_reproduced": diff[:20], **out}


def s40_list(cache: Path, tmp: Path) -> dict:
    """The daily-list precision gate with re-derived calibration (its threshold stays 0.95 either way)."""
    scale, _ = copies()
    pub, out = load(R / "daily_list/result.json"), {}
    gold = load(LABELS)["labels"]["val"]
    z = np.load(cache / "s30/onnx/logits_m1_pinned.npz")
    raw = {t: {s: z[f"{s}/b1/{t}"] for s in ("val", "test")} for t in CORE}
    for which in ("old", "new"):
        path = SERVED_TH
        if which == "new":
            doc = load(SERVED_TH)
            for t, p in read_preds(SERVED_DIR).items():
                if t in CORE:
                    doc["tasks"][t]["temperature"] = recalibrate(p, gold[t], scale, raw[t])["temperature"]  # fmt: skip
            path = tmp / "th.json"
            path.write_text(json.dumps(doc), encoding="utf-8")
        daily_list.THRESHOLDS = path
        out[which] = json.loads(json.dumps(daily_list.measure(R / "daily_list/tau.json", tmp / "o.json")))  # fmt: skip
    diff = differences(pub, out["old"])
    return {"reproduces": not diff, "not_reproduced": diff[:20], **out}


def seed_run(name: str, ledger: Path, cache: Path, tmp: Path) -> dict:
    """One seed run with every validation choice made without the copies (22 safety-val, 2 scale-val)."""
    scale, safety = copies()
    root, gold = cache / "s23/seeds", load(LABELS)["labels"]["val"]
    for src in [root / name / "out", *sorted((root / name / "cpu").iterdir())]:
        if not (src / "safety_pred.json").exists():
            continue
        dst = tmp / src.relative_to(root)
        dst.mkdir(parents=True)
        for f in [*src.glob("pred_*.json"), src / "metadata.json", src / "safety_pred.json"]:
            if f.exists():
                (dst / f.name).write_bytes(f.read_bytes())
        for t in CORE:
            q = recalibrate(load(src / f"pred_{t}.json"), gold[t], scale)
            (dst / f"pred_{t}.json").write_text(json.dumps(q), encoding="utf-8")
        s = load(src / "safety_pred.json")
        z = {k: np.log(np.clip(np.array(v["probs"]), 5e-7, 1)) * s["temperature"] for k, v in s["splits"].items()}  # fmt: skip
        for k, v in s["splits"].items():
            keep = [j for j, i in enumerate(v["ids"]) if k == "test" or i not in safety]
            s["splits"][k] = {"ids": [v["ids"][j] for j in keep], "probs": np.round(runtime.softmax(z[k][keep] / q["temperature"]), 6).tolist()}  # fmt: skip
        s["temperature"] = q["temperature"]
        if s.get("decision_threshold") is not None:
            s["decision_threshold"] = q["decision"]["thresholds"]["high"]["threshold"]
        (dst / "safety_pred.json").write_text(json.dumps(s), encoding="utf-8")
    S = seed_module(f"{name[0]}_seed{name[1:]}")
    S.LEDGER = str(ledger)
    return json.loads(json.dumps(S.summarize(name[0], int(name[1:]), tmp)))


def job(args: tuple) -> tuple[str, dict]:
    name, cache, f15 = args
    _use(LEDGER)
    SE.LEDGER = str(LEDGER)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        if name == "amendment14_laptop":
            return name, amendment14_laptop(cache, f15, tmp)
        if name == "amendment16":
            return name, amendment16(cache)
        if name == "s40_list":
            return name, s40_list(cache, tmp)
        return name, seed_run(name, ledgers(tmp)["new"], cache, tmp / "runs")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--f15-safety", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    names = ["amendment14_laptop", "amendment16", "s40_list", *(f"{x}{s}" for x in "AB" for s in range(42, 47))]  # fmt: skip
    with Pool(5) as pool:
        res = dict(pool.imap_unordered(job, [(n, a.cache, a.f15_safety) for n in names]))
    new = seeds.aggregate([res.pop(n) for n in names[3:]])
    old = load(R / "s41_rescore/rescore.json")["results"]["seeds:aggregate"]["new"]
    res["seeds"] = {"old": old, "new": json.loads(json.dumps(new))}
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
