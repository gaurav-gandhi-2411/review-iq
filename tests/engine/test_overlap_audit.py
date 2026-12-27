"""The overlap audit must find every planted overlap, and agree with a brute-force comparison."""

from __future__ import annotations

import random
from itertools import combinations

from engine.labelling import overlap_audit as O
from engine.labelling.leakage_neardup import CONTAIN, JACCARD, MIN_QUOTE_CHARS, norm, shingles
from engine.labelling.pilot_sample import clean
from engine.labelling.scale_sample import text_sha

WORDS = [
    "fabric",
    "zip",
    "sleeve",
    "refund",
    "broke",
    "late",
    "size",
    "colour",
    "smell",
    "taste",
    "packet",
    "cream",
    "pump",
    "lid",
    "washed",
    "twice",
    "before",
    "gift",
    "soft",
]


def _rows(texts: list[str], name: str = "fresh15") -> list[dict]:
    return [{"set": name, "id": f"{name}-{k}", "sha": text_sha(clean(t)), "norm": norm(t)} for k, t in enumerate(texts)]  # fmt: skip


def test_each_kind_of_overlap_is_found_and_counted_for_its_pair() -> None:
    base = "the fabric pilled after two washes and the stitching came apart on the left sleeve near the cuff"
    a = _rows([base, "completely different words about a jar of face cream with a broken pump"])
    b = _rows([base.upper() + "!!"], "scale-train")  # same letters and digits
    c = _rows([base.replace("pilled", "piled")], "fresh16")  # one letter dropped
    d = _rows(["A customer wrote to say that " + base + " and we were very sorry to read that indeed"], "train16-train16")  # fmt: skip
    rows = a + b + c + d
    res = O.table(rows, O.compare(rows))
    cell = {(p["a"], p["b"]): p for p in res["pairs"]}
    assert cell["fresh15", "scale-train"]["exact"] == 1
    assert cell["fresh15", "fresh16"]["near"] == 1
    assert cell["fresh15", "train16-train16"]["quoted"] == 1
    kinds = {(h["kind"], *h["ids"]) for h in res["cross_set_hits_touching_a_sealed_set"]}
    assert ("exact", "fresh15-0", "scale-train-0") in kinds and len(kinds) >= 4


def test_the_filters_agree_with_brute_force() -> None:
    rnd = random.Random(42)
    texts = [" ".join(rnd.choice(WORDS) for _ in range(rnd.randint(4, 25))) for _ in range(80)]
    texts += [t.replace("a", "e", 1) for t in texts[:25]] + [f"note {t} thanks" for t in texts[25:50]] + texts[:5]  # fmt: skip
    rows = _rows(texts)
    brute = {}
    for i, j in combinations(range(len(rows)), 2):
        x, y = rows[i]["norm"], rows[j]["norm"]
        gx, gy, rx, ry = shingles(x, 4), shingles(y, 4), shingles(x, 12), shingles(y, 12)
        jac, both = len(gx & gy) / len(gx | gy), len(rx & ry)
        quoted = (len(x) >= MIN_QUOTE_CHARS and both / len(rx) >= CONTAIN) or (len(y) >= MIN_QUOTE_CHARS and both / len(ry) >= CONTAIN)  # fmt: skip
        if x == y:
            brute[i, j] = "exact"
        elif jac >= JACCARD:
            brute[i, j] = "near"
        elif quoted:
            brute[i, j] = "quoted"
        elif jac >= O.LOOSE:
            brute[i, j] = "loose"
    assert {(i, j): k for i, j, k in O.compare(rows)} == brute
    assert set(brute.values()) == {"exact", "near", "quoted", "loose"}


def test_prompt_strings_reach_the_judge_examples() -> None:
    from pathlib import Path

    root = Path(O.__file__).resolve().parents[2]
    assert all((root / f).exists() and O.prompt_strings(root / f) for f in O.FEWSHOT_FILES)
