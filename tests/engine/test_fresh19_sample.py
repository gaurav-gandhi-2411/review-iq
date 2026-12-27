"""Amendment 19 draw: block rules, disjointness, determinism, exclusion of everything the ledger knows, refusal guards."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from engine.labelling import fresh19_sample as F
from engine.labelling.fresh_sample import NearDupIndex
from tests.engine.test_fresh16_sample import _pool


@pytest.fixture
def small(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[dict]]:
    monkeypatch.setattr(F, "PER_CATEGORY", {"N": 10, "S": 20})
    monkeypatch.setattr(F, "TOPUP_PER_CATEGORY", {"N": 5, "S": 5})
    return {c: _pool(c, 400, seed=i) for i, c in enumerate(F.CATEGORIES)}


def test_blocks_are_disjoint_and_follow_their_star_rule(small: dict) -> None:
    rows = F.draw_sealed(small, NearDupIndex())
    n = [r for r in rows if r["block"] == "N"]
    s = [r for r in rows if r["block"] == "S"]
    assert (len(n), len(s)) == (30, 60)
    assert all(r["stars"] >= 4 for r in s) and any(r["stars"] < 4 for r in n)
    assert len({r["sha"] for r in rows}) == 90 == len({r["id"] for r in rows})
    assert all(r["split"] == "test" and r["stratum"] == r["category"] for r in rows)


def test_the_draw_depends_only_on_the_seed(small: dict) -> None:
    a, b = (F.draw_sealed(small, NearDupIndex()) for _ in range(2))
    assert [(r["id"], r["sha"]) for r in a] == [(r["id"], r["sha"]) for r in b]


def test_an_earlier_text_is_never_drawn(small: dict) -> None:
    victims = {r["text"] for r in F.draw_sealed(small, NearDupIndex())[:5]}
    index = NearDupIndex()
    for t in victims:
        index.add(t)
    assert not victims & {r["text"] for r in F.draw_sealed(small, index)}


def test_topups_use_their_own_seed_and_block(small: dict) -> None:
    for kind in ("N", "S"):
        top = F.draw_sealed(small, NearDupIndex(), kind)
        assert len(top) == 15 and {r["block"] for r in top} == {f"{kind}2"}
    assert all(r["stars"] >= 4 for r in top)
    assert len(set(F.SEEDS.values())) == 3 and min(F.SEEDS.values()) > 52


def test_registered_sizes_are_expected_to_reach_300_positives() -> None:
    assert F.PER_CATEGORY["N"] * 3 * (268 + 260) / 3600 >= 300
    assert F.PER_CATEGORY["S"] * 3 * 301 / 8100 >= 300


def test_a_missing_prior_text_stops_the_draw() -> None:
    with pytest.raises(SystemExit, match="no text"):
        F.banned_and_checked(["only one text"], str(F.LL.LEDGER))


def test_an_unregistered_manifest_stops_the_draw(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(F.LL, "SEALED_MANIFESTS", F.LL.SEALED_MANIFESTS[:-1])
    with pytest.raises(SystemExit, match="ledger is incomplete"):
        F.banned_and_checked([], str(F.LL.LEDGER))


def test_every_item_of_every_manifest_is_banned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(F, "text_sha", lambda t: t)
    monkeypatch.setattr(F, "clean", lambda t: t)
    every = {i["sha"] for _, items in F.LL.manifests() for i in items}
    entries = json.loads(F.LL.LEDGER.read_text(encoding="utf-8"))["entries"]
    banned, info = F.banned_and_checked(list(every | set(entries)), str(F.LL.LEDGER))
    assert every <= banned and info["ledger"]["hashes"] == len(entries) > 0


def test_the_draw_refuses_without_the_registration(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"],
        check=True,
    )  # fmt: skip
    with pytest.raises(SystemExit, match="register it before drawing"):
        F.registered_commit(tmp_path)
