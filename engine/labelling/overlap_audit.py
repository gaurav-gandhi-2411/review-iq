"""Direct overlap audit: every review set ever drawn for the review-intent work, compared pair by pair from the private texts.

    python -m engine.labelling.overlap_audit --cache D:/ml-cache --out reports/labelling/overlap_audit.json

Written in S41, after the ledger exclusion was found to have banned nothing since fresh15. It does not trust any manifest: hashes are
recomputed from text and must equal the committed ones. Three comparisons per pair, each lossless:
  exact   same content hash (`text_sha` of the cleaned text), or same letters and digits after `leakage_neardup.norm`;
  near    not exact, Jaccard of 4-character shingle sets >= 0.9 (the rule every draw registered); 0.8 to 0.9 is counted apart;
  quoted  neither, one review of 40+ characters has >= 90 percent of its 12-character runs inside the other.
Few-shot text (judge prompts, product prompts, the few-shot arm) is one more set. Output: counts and ids, never text.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import re
from collections import Counter, defaultdict
from itertools import combinations_with_replacement
from pathlib import Path

from engine.labelling.leakage_neardup import CONTAIN, JACCARD, MIN_QUOTE_CHARS, shingles
from engine.labelling.textnorm import clean, norm, text_sha

LOOSE = 0.8
# manifest folder (or split file) -> private text file under the cache
SOURCES = {
    "pilot1": ("pilot1/manifest.json", "review-intent/pilot1.jsonl"),
    "pilot2": ("pilot2/manifest.json", "review-intent/pilot2.jsonl"),
    "pilot3": ("pilot3/manifest.json", "review-intent/pilot3.jsonl"),
    "scale": ("scale/manifest.json", "review-intent/scale.jsonl"),
    "safety": ("safety/split.json", "s23/safety_items.jsonl"),
    "fresh15": ("fresh15/manifest.json", "s28/fresh15.jsonl"),
    "fresh16": ("fresh16/manifest.json", "s30/fresh16/fresh16.jsonl"),
    "train16": ("train16/manifest.json", "s30/fresh16/train16.jsonl"),
    "fresh17": ("fresh17/manifest.json", "s31/fresh17/fresh17.jsonl"),
    "fresh18": ("fresh18/manifest.json", "s33/fresh18/fresh18.jsonl"),
    "fresh19": ("fresh19/manifest.json", "s41/fresh19/fresh19.jsonl"),
}
SPLIT_SETS = {"scale", "safety", "train16"}
SEALED = ("scale-test", "safety-test", "fresh15", "fresh16", "fresh17", "fresh18", "fresh19")
FEWSHOT_FILES = [
    "engine/labelling/prompts.py", "engine/labelling/prompts_v2.py", "engine/labelling/prompts_v3.py", "engine/intent/llm_moat.py",
    "app/core/prompts/en.py", "app/core/prompts/hi.py", "app/core/prompts/hi_en.py", "app/core/prompts/reply.py",
    "app/core/prompts/authenticity.py", "eval/experiments/buy_again_fewshot.py",
]  # fmt: skip


def prompt_strings(path: Path) -> list[str]:
    """Every line, and every quoted part of a line, of every string literal in a prompt file."""
    out: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for ln in [node.value, *node.value.splitlines()]:
                out |= {ln, *re.findall(r"[\"“]([^\"”]{15,})[\"”]", ln)}
    return sorted(s for s in out if len(norm(s)) >= 15)


def load_sets(cache: Path, root: Path) -> list[dict]:
    rows: list[dict] = []
    for name, (manifest, texts) in SOURCES.items():
        items = json.loads((root / "reports/labelling" / manifest).read_text(encoding="utf-8"))["items"]  # fmt: skip
        text = {}
        for ln in (cache / texts).read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                text[r["id"]] = r["text"]
        if set(text) != {i["id"] for i in items}:
            raise SystemExit(f"{name}: private texts and manifest hold different ids")
        for i in items:
            c = clean(text[i["id"]])
            if text_sha(c) != i["sha"]:
                raise SystemExit(f"{name}: {i['id']} does not hash to its manifest entry")
            s = f"{name}-{i['split']}" if name in SPLIT_SETS else name
            rows.append({"set": s, "id": i["id"], "sha": i["sha"], "norm": norm(c)})
    for rel in FEWSHOT_FILES:
        for k, s in enumerate(prompt_strings(root / rel)):
            rows.append({"set": "few-shot text", "id": f"{rel}#{k}", "sha": text_sha(clean(s)), "norm": norm(s)})  # fmt: skip
    return rows


def compare(rows: list[dict], loose: float = LOOSE) -> list[tuple[int, int, str]]:
    """(i, j, kind) for i < j; kind = exact | near | quoted | loose."""
    grams = [frozenset(shingles(r["norm"], 4)) for r in rows]
    found: dict[tuple[int, int], str] = {}
    for key in ("sha", "norm"):
        same: dict[str, list[int]] = defaultdict(list)
        for i, r in enumerate(rows):
            same[r[key]].append(i)
        for ix in same.values():
            found |= {(i, j): "exact" for a, i in enumerate(ix) for j in ix[a + 1 :]}
    # Prefix filter: sets with Jaccard >= t share one of their |x| - ceil(t|x|) + 1 rarest elements.
    freq = Counter(g for s in grams for g in s)
    posting: dict[int, list[int]] = defaultdict(list)
    for j, s in enumerate(grams):
        prefix = sorted(s, key=lambda g: (freq[g], g))[: len(s) - math.ceil(loose * len(s)) + 1]
        for i in {i for g in prefix for i in posting[g]}:
            if (i, j) in found or not loose * len(s) <= len(grams[i]) <= len(s) / loose:
                continue
            jac = len(s & grams[i]) / len(s | grams[i])
            if jac >= loose:
                found[i, j] = "near" if jac >= JACCARD else "loose"
        for g in prefix:
            posting[g].append(j)
    runs = [shingles(r["norm"], 12) for r in rows]
    where: dict[int, list[int]] = defaultdict(list)
    for i, s in enumerate(runs):
        for g in s:
            where[g].append(i)
    for i, s in enumerate(runs):
        if len(rows[i]["norm"]) < MIN_QUOTE_CHARS:
            continue
        for j, c in Counter(j for g in s for j in where[g]).items():
            pair = (min(i, j), max(i, j))
            if i != j and c / len(s) >= CONTAIN and found.get(pair, "loose") == "loose":
                found[pair] = "quoted"
    return [(i, j, k) for (i, j), k in sorted(found.items())]


def table(rows: list[dict], pairs: list[tuple[int, int, str]]) -> dict:
    names = list(dict.fromkeys(r["set"] for r in rows))
    order = {n: k for k, n in enumerate(names)}
    cells = {(a, b): {"exact": 0, "near": 0, "quoted": 0, "loose_0_8_to_0_9": 0} for a, b in combinations_with_replacement(names, 2)}  # fmt: skip
    hits = []
    for i, j, kind in pairs:
        a, b = sorted((rows[i], rows[j]), key=lambda r: order[r["set"]])
        cells[a["set"], b["set"]]["loose_0_8_to_0_9" if kind == "loose" else kind] += 1
        if kind != "loose" and a["set"] != b["set"] and {a["set"], b["set"]} & set(SEALED):
            hits.append({"kind": kind, "sets": [a["set"], b["set"]], "ids": [a["id"], b["id"]]})
    size = Counter(r["set"] for r in rows)
    return {
        "sizes": {n: size[n] for n in names},
        "sealed_sets": list(SEALED),
        "pairs": [{"a": a, "b": b, **c} for (a, b), c in cells.items() if a != b],
        "within_one_set": [{"set": a, **c} for (a, b), c in cells.items() if a == b],
        "cross_set_hits_touching_a_sealed_set": hits,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = load_sets(a.cache, Path(__file__).resolve().parents[2])
    res = table(rows, compare(rows))
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res["sizes"]))
    for p in res["pairs"]:
        if any(p[k] for k in ("exact", "near", "quoted", "loose_0_8_to_0_9")):
            print(p)
    print("hits touching a sealed set:", len(res["cross_set_hits_touching_a_sealed_set"]))


if __name__ == "__main__":
    main()
