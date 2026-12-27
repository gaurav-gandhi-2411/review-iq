"""S41: rescore every published result of the original sealed set without the six reviews that had a training or pilot copy.

    PYTHONPATH=. python -m engine.intent.s41_rescore --cache D:/ml-cache --out reports/intent/s41_rescore/rescore.json

Each published file is recomputed twice by the SAME functions that produced it: with the exclusions of the time, where the result must
equal the published file (`reproduces`), and with the six reviews excluded too. No model runs; only stored predictions are read.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path
from types import ModuleType

R = Path("reports/intent")
LEDGER = Path("reports/labelling/ledger.json")
MANIFEST = Path("reports/labelling/scale/manifest.json")
SIX = [f"scale-vernacular-{n}" for n in ("0021", "0024", "0028", "0031", "0087", "0101")]
CORE = ("needs_action", "broad_intent", "sentiment", "urgency")
CPU = ("fp32_cpu", "int8_ffn_full", "int8_full", "int8_linear", "int8_perchannel", "int8_perchannel_full")  # fmt: skip
EVALS = (
    {r: R / r for r in ("run1", "run2", "run2_local", "run3")}
    | {f"{r}_{v}": R / f"{r}_cpu" / v for r in ("run2", "run3") for v in CPU}
    | {f"run2_{v}": R / "run2_cpu" / v for v in ("onnx_static_int8", "onnx_static_int8_x64")}
)
SKIP = {"provenance", "code_commit", "summary_commit"}  # paths, dates and commits, not results


def load(p: Path | str) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def differences(pub: object, got: object, at: str = "") -> list[str]:
    """Paths where a recomputed document differs from the published one (floats to 1e-9; NaN equals NaN), ignoring provenance.

    A published field that is missing now is a difference; a field the evaluator gained after publication is not."""
    if isinstance(pub, dict) and isinstance(got, dict):
        out = []
        for k in sorted(set(pub) - SKIP):
            out += differences(pub[k], got[k], f"{at}/{k}") if k in got else [f"{at}/{k} (missing)"]
        return out
    if isinstance(pub, list) and isinstance(got, list) and len(pub) == len(got):
        return [d for i, (x, y) in enumerate(zip(pub, got, strict=True)) for d in differences(x, y, f"{at}/{i}")]  # fmt: skip
    if isinstance(pub, float | int) and isinstance(got, float | int):
        same = math.isclose(pub, got, rel_tol=1e-9, abs_tol=1e-9) or (pub != pub and got != got)
        return [] if same else [at]
    return [] if pub == got else [at]


def ledgers(tmp: Path) -> dict[str, Path]:
    doc = load(LEDGER)
    sha = {i["id"]: i["sha"] for i in load(MANIFEST)["items"]}
    six = {sha[i] for i in SIX}
    if not six <= set(doc["sealed_excluded"]):
        raise SystemExit("the ledger does not exclude the six reviews: rebuild it first")
    out = {}
    for name, excl in (("old", set(doc["sealed_excluded"]) - six), ("new", set(doc["sealed_excluded"]))):  # fmt: skip
        out[name] = tmp / f"ledger_{name}.json"
        out[name].write_text(json.dumps({**doc, "sealed_excluded": sorted(excl)}), encoding="utf-8")
    return out


def run_eval(name: str, ledger: Path, cache: Path) -> tuple[dict, dict]:
    from engine.intent import evaluate as E
    from engine.labelling.scale_report import _nan_to_none

    pub = load(R / f"eval_{name}.json")
    manifest, preds = load(MANIFEST), {}
    for f in sorted(EVALS[name].glob("pred_*.json")):
        d = load(f)
        preds[d["task"]] = d
    E.drop_excluded(preds, manifest, set(load(ledger)["sealed_excluded"]))
    cl = load(R / "sealed_clusters.json")["clusters"] if pub["provenance"].get("clusters") else None
    strata = {r["id"]: r["stratum"] for r in manifest["items"]}
    labels = load(R / "labels/labels.json")
    got = E.evaluate_all(labels, preds, strata, pub["n_boot"], cl, pub.get("decision_mode", "argmax"))  # fmt: skip
    if any("baselines" in v for v in pub["tasks"].values()):
        from engine.intent.baselines import attach_baselines
        from engine.intent.labels import load_texts
        from engine.labelling.scale_report import load_items

        judges = load_items([MANIFEST.parent / f"judges_{x}" for x in "ABS"])
        attach_baselines(got, labels, preds, load_texts(cache / "review-intent/scale.jsonl"), judges, strata, pub["n_boot"])  # fmt: skip
    return pub["tasks"], json.loads(json.dumps(_nan_to_none(got)))


def run_comparison(ledger: Path, cache: Path) -> tuple[dict, dict]:
    from engine.intent import run3_compare as C

    pub, labels, manifest = load(R / "run3/comparison.json"), load(R / "labels/labels.json"), load(MANIFEST)  # fmt: skip
    ex = set(load(ledger)["sealed_excluded"])
    runs = {n: C.load_run(R / n, manifest, ex) for n in ("run2", "run2_local", "run3")}
    mode = pub.get("decision_mode", "argmax")
    base = {t: C.compare_task(labels, runs, "run2", t, 1000, mode) for t in C.CORE}
    v = C.verdict(base, load(R / "run3/safety_eval.json"), "run2", "run3", "run2_local")
    got = {"base_sealed_set": base, "verdict": v}
    return {k: pub[k] for k in got}, json.loads(json.dumps(got))


def _use(ledger: Path) -> None:
    from engine.labelling import leakage_ledger as LL

    ex = set(load(ledger)["sealed_excluded"])
    LL.exclusions = lambda: ex


LLM = {
    "zs": "s23/llm_local/openai_gpt-oss-20b__local.jsonl",
    "fs": "s24/llm_local_fs/openai_gpt-oss-20b__local_fewshot.jsonl",
    "zs2": "s25/llm_local_v2/openai_gpt-oss-20b__local_v2.jsonl",
    "fs2": "s25/llm_local_v2/openai_gpt-oss-20b__local_fewshot_v2.jsonl",
    "groq": "s23/llm/openai_gpt-oss-20b.jsonl",
}
MOAT = {"moat_compare_20b": ("zs", "fs"), "moat_local20b_fewshot_v2/moat_compare_v2": ("zs2", "fs2")}  # fmt: skip


def run_moat(name: str, ledger: Path, cache: Path) -> tuple[dict, dict]:
    """The registered 20b-vs-encoder comparison on matched reviews, with its verdicts."""
    from engine.intent import moat_compare20b as MC

    _use(ledger)
    zs, fs = MOAT[name]
    got = MC.build(cache / LLM[zs], cache / LLM[fs], cache / LLM["groq"])
    return load(R / f"{name}.json"), json.loads(json.dumps(got))


COMPARE = {
    "moat_local20b/compare_local": ("run1", {"openai_gpt-oss-20b__local": "zs"}),
    "moat_local20b_fewshot/compare_local_fewshot": ("run1", {"openai_gpt-oss-20b__local_fewshot": "fs", "openai_gpt-oss-20b__local_first300": "zs"}),
    "moat_local20b_fewshot_v2/compare_local_v2": ("run2", {"openai_gpt-oss-20b__local_fewshot_v2": "fs2", "openai_gpt-oss-20b__local_v2": "zs2"}),
}  # fmt: skip


def run_compare(name: str, ledger: Path, cache: Path) -> tuple[dict, dict]:
    """20b on every sealed review it answered, beside the encoder (`llm_moat compare`)."""
    from engine.intent import llm_moat as M

    _use(ledger)
    keep, (enc, files) = set(M.sealed_ids()), COMPARE[name]
    with tempfile.TemporaryDirectory() as d:
        for stem, key in files.items():
            if stem.endswith("_first300"):
                keep = {json.loads(ln)["id"] for ln in (cache / LLM["fs"]).open(encoding="utf-8")} & keep  # fmt: skip
            rows = [ln for ln in (cache / LLM[key]).read_text(encoding="utf-8").splitlines() if ln.strip() and json.loads(ln)["id"] in keep]  # fmt: skip
            (Path(d) / f"{stem}.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
        out = Path(d) / "compare.json"
        M.compare(Path(d), R / enc, out)
        return load(R / f"{name}.json"), load(out)


ROUTER = {"encoder_first": ("onnx_static_int8", "thresholds_run2_onnx_static_int8.json"),
          "encoder_first_x64": ("onnx_static_int8_x64", "thresholds_run2_onnx_static_int8_x64.json")}  # fmt: skip


def run_router(name: str, ledger: Path, cache: Path) -> tuple[dict, dict]:
    """Amendment 14, the part on this sealed set (its safety part uses other reviews and does not change)."""
    from app.core.classify import runtime

    from engine.intent import encoder_first_eval as EF

    _use(ledger)
    pred, th = ROUTER[name]
    EF.PRED = R / "run2_cpu" / pred
    got = EF.sealed_part(runtime.load_thresholds(Path("app/core/classify") / th))
    return load(R / f"{name}/result.json")["sealed_set"], json.loads(json.dumps(got))


def seed_module(name: str) -> ModuleType:
    """`seed_runs` without torch: it needs only the variant names of `quantize`, and the published file lists the same names."""
    stub = ModuleType("engine.intent.quantize")
    stub.VARIANTS = tuple(v for v in load(R / f"run3_seeds/runs/{name}.json")["variants"] if v != "fp32_gpu")  # type: ignore[attr-defined]  # fmt: skip
    sys.modules.setdefault("engine.intent.quantize", stub)
    from engine.intent import seed_runs

    return seed_runs


def run_seed(name: str, ledger: Path, cache: Path) -> tuple[dict, dict]:
    S = seed_module(name)
    S.LEDGER = str(ledger)
    arm, seed = name.split("_seed")
    return load(R / f"run3_seeds/runs/{name}.json"), json.loads(json.dumps(S.summarize(arm, int(seed), cache / "s23/seeds")))  # fmt: skip


JOBS = (
    [(run_eval, n) for n in EVALS] + [(run_comparison, None)] + [(run_moat, n) for n in MOAT]
    + [(run_compare, n) for n in COMPARE] + [(run_router, n) for n in ROUTER]
    + [(run_seed, f"{a}_seed{s}") for a in "AB" for s in range(42, 47)]
)  # fmt: skip


def one(args: tuple) -> tuple[str, dict]:
    (fn, name), paths, cache = args
    res: dict = {}
    for which in ("old", "new"):
        pub, got = fn(*([name] if name else []), paths[which], cache)
        res[which] = got
        if which == "old":
            d = differences(pub, got)
            res["reproduces"], res["not_reproduced"] = not d, d[:20]
    return f"{fn.__name__[4:]}:{name or 'run3/comparison'}", res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        paths = ledgers(Path(tmp))
        with Pool(a.workers) as pool:
            res = dict(pool.imap_unordered(one, [(j, paths, a.cache) for j in JOBS], chunksize=1))
    from engine.intent import seeds

    agg = {w: json.loads(json.dumps(seeds.aggregate([v[w] for k, v in res.items() if k.startswith("seed:")]))) for w in ("old", "new")}  # fmt: skip
    d = differences(load(R / "run3_seeds/aggregate.json"), agg["old"])
    res["seeds:aggregate"] = {**agg, "reproduces": not d, "not_reproduced": d[:20]}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    doc = {"removed_reviews": SIX, "results": dict(sorted(res.items()))}
    a.out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    for k, v in sorted(res.items()):
        print(k, "reproduces" if v["reproduces"] else f"DOES NOT REPRODUCE: {v['not_reproduced'][:4]}")  # fmt: skip


if __name__ == "__main__":
    main()
