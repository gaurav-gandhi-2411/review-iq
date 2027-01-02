"""S41 rescore: the comparison helper notices a difference, and the committed result is a true reproduction without the six copies."""

from __future__ import annotations

import json

from engine.intent import s41_rescore as S


def test_differences_finds_changes_and_ignores_provenance() -> None:
    a = {"x": [1.0, {"k": 2}], "provenance": "a", "p": True}
    assert S.differences(a, {"x": [1.0 + 1e-12, {"k": 2}], "provenance": "b", "p": True}) == []
    assert S.differences(a, {"x": [1.0, {"k": 3}], "p": True}) == ["/x/1/k"]
    assert S.differences({"a": 1, "b": 2}, {"a": 1}) == ["/b (missing)"]
    assert S.differences({"a": float("nan")}, {"a": float("nan"), "added_later": 2}) == []
    assert S.differences({"a": None}, {"a": 0.0}) == ["/a"]
    assert S.differences([1], [1, 2]) == [""]


def test_the_committed_result_reproduces_every_published_file() -> None:
    doc = json.loads((S.R / "s41_rescore/rescore.json").read_text(encoding="utf-8"))
    assert len(doc["results"]) == len(S.JOBS) + 1
    assert [k for k, v in doc["results"].items() if not v["reproduces"]] == []


def test_the_six_reviews_are_the_ledgers_new_exclusions() -> None:
    sha = {i["id"]: i["sha"] for i in S.load(S.MANIFEST)["items"]}
    ledger = S.load(S.LEDGER)
    assert {sha[i] for i in S.SIX} <= set(ledger["sealed_excluded"]) and len(S.SIX) == 6
