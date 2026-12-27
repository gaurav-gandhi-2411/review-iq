"""One normalisation decides when two reviews are the same, in every draw, split and ledger check (S41)."""

from __future__ import annotations

import ast
import json
import random
from pathlib import Path

import pandas as pd
import pytest
from engine.labelling import leakage_ledger as LL
from engine.labelling import mine_safety, safety_panel, safety_split
from engine.labelling import scale_sample as SS
from engine.labelling import textnorm as TN
from engine.labelling.fresh_sample import NearDupIndex

A, B = "Pesa vasool, good item", "pesa vasool good item"
SPELLINGS = [A, B, "PESA VASOOL - good item!!", "Pesa  vasool<br />good item 👍", "pesa vasool &amp; good item"]  # fmt: skip


def test_spellings_of_one_review_share_a_key_and_different_reviews_do_not() -> None:
    assert len({TN.text_key(s) for s in SPELLINGS}) == 1
    assert len({TN.text_sha(TN.clean(s)) for s in SPELLINGS}) == len(SPELLINGS)  # why hashes failed
    assert TN.text_key(A) != TN.text_key("Pesa vasool, bad item")
    assert TN.text_key("👍👍") != TN.text_key("😡😡")  # nothing left after norm: not all the same


def test_a_review_known_under_one_spelling_is_excluded_under_every_other(tmp_path, monkeypatch) -> None:  # noqa: ANN001  # fmt: skip
    sha = TN.text_sha(TN.clean(A))
    keys = tmp_path / "text_keys.json"
    keys.write_text(json.dumps({"keys": {sha: TN.text_key(A)}}))
    monkeypatch.setattr(TN, "KEYS", keys)
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"entries": {sha: "scale-train"}}))
    banned, _ = SS.load_banned([], str(ledger))
    assert all(TN.is_known(s, banned) for s in SPELLINGS)

    other = "a different review that nobody has seen before, long enough for the limits"
    frame = pd.DataFrame({"text": [*SPELLINGS, other], "stars": [5.0] * 6})
    pools, stats = SS.build_pools({"vernacular": frame}, banned)
    assert [t for t, _, _ in pools["vernacular"]] == [other]
    assert stats["vernacular"]["excluded_as_seen_before"] == 1
    index = NearDupIndex()
    index.add(A)
    assert all(index.hit(s) for s in SPELLINGS)


def test_a_pool_keeps_one_spelling_and_every_split_agrees_on_it() -> None:
    frame = pd.DataFrame({"text": SPELLINGS, "stars": [5.0] * 5})
    pools, _ = SS.build_pools({"vernacular": frame}, set())
    assert len(pools["vernacular"]) == 1
    rnd = random.Random(42)
    words = "good bad item shoe size colour late broken soft cream".split()  # noqa: SIM905
    for _ in range(300):
        t = " ".join(rnd.choice(words) for _ in range(8))
        variant = t.upper().replace(" ", ", ") + "!"
        rows = [SS.draw({"apparel": [(x, 5.0, TN.text_sha(x))]}, 1)[0]["split"] for x in (t, variant)]  # fmt: skip
        assert rows[0] == rows[1]
        assert safety_split.split_of(TN.text_key(t)) == safety_split.split_of(TN.text_key(variant))


def test_the_ledger_finds_a_sealed_copy_and_a_validation_copy_under_another_spelling() -> None:
    keys = {"s1": "k1", "t1": "k1", "v1": "k2", "p1": "k2", "s2": "k3", "d1": "k3"}
    entries = {"t1": "scale-train", "v1": "scale-val", "p1": "pilot2", "d1": "safety-dropped"}
    assert LL.sealed_copies({"s1", "s2"}, entries, keys) == {"s1"}
    assert LL.validation_copies(entries, keys) == {"v1"}


@pytest.mark.parametrize("field", ["sealed_excluded", "validation_copies"])
def test_the_committed_ledger_lists_every_copy(field: str) -> None:
    ledger, keys = json.loads(LL.LEDGER.read_text(encoding="utf-8")), TN.load_keys()
    sealed = LL.sealed_hashes()
    assert not (sealed | set(ledger["entries"])) - set(keys)
    found = (
        LL.sealed_copies(sealed, ledger["entries"], keys)
        if field == "sealed_excluded"
        else LL.validation_copies(ledger["entries"], keys)
    )
    assert found and found <= set(ledger[field])


def test_no_other_module_normalises_or_hashes_review_text() -> None:
    """A second definition is how the splits came to disagree. `prompts_v2._norm` checks quoted evidence, not identity."""
    root = Path(TN.__file__).resolve().parents[2]
    bad = []
    for p in [*(root / "engine" / "labelling").glob("*.py"), *(root / "engine" / "intent").glob("*.py")]:  # fmt: skip
        if p.name in ("textnorm.py", "prompts_v2.py"):
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.FunctionDef) and n.name in ("clean", "norm", "text_sha", "text_key"):  # fmt: skip
                bad.append(f"{p.name}: defines {n.name}")
            if isinstance(n, ast.Attribute) and n.attr == "casefold":
                bad.append(f"{p.name}: casefold")
            if isinstance(n, ast.Attribute) and n.attr == "normalize" and getattr(n.value, "id", "") == "unicodedata":  # fmt: skip
                bad.append(f"{p.name}: unicodedata.normalize")
            if isinstance(n, ast.Attribute) and n.attr == "encode" and "lower" in ast.unparse(n.value):  # fmt: skip
                bad.append(f"{p.name}: hashes lowercased text")
    assert bad == []
    for mod in (SS, mine_safety, safety_panel, safety_split):
        assert mod.text_key is TN.text_key
