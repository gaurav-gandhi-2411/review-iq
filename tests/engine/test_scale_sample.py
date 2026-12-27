from __future__ import annotations

import json

import pandas as pd
import pytest
from engine.labelling import scale_sample as SS


def _frames(n: int) -> dict:
    def mk(p: str, k: int) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "text": [
                    f"{p} review number {i} is fine and long enough to pass the length filter"
                    for i in range(k)
                ],
                "stars": [4.0] * k,
            }
        )

    return {
        "apparel": mk("a", n),
        "food": mk("f", n),
        "beauty": mk("b", n),
        "vernacular": mk("v", 30),
    }


def test_split_is_deterministic_and_roughly_15_percent_test() -> None:
    shas = [f"{i:016x}" for i in range(20000)]
    sp = [SS.split_of(s) for s in shas]
    assert sp == [SS.split_of(s) for s in shas]
    assert abs(sp.count("test") / len(sp) - 0.15) < 0.01
    assert abs(sp.count("val") / len(sp) - 0.085) < 0.01


def test_allocation_caps_small_pool_and_splits_rest_equally() -> None:
    a = SS.allocate({"apparel": 9000, "food": 9000, "beauty": 9000, "vernacular": 150}, 5000)
    assert a["vernacular"] == 150 and sum(a.values()) == 5000
    eng = [a["apparel"], a["food"], a["beauty"]]
    assert max(eng) - min(eng) <= 1


def test_draw_excludes_banned_and_manifest_has_no_text() -> None:
    frames = _frames(400)
    first, _ = SS.build_pools(frames, set())
    banned = {s for _, _, s in first["apparel"][:100]} | {s for _, _, s in first["food"][:50]}
    pools, stats = SS.build_pools(frames, banned)
    assert stats["apparel"]["excluded_as_seen_before"] == 100
    rows = SS.draw(pools, 300)
    assert rows == SS.draw(pools, 300)  # seeded
    assert not ({r["sha"] for r in rows} & banned)
    assert len({r["sha"] for r in rows}) == len(rows)
    man = SS.manifest_of(rows, {"manifests": {}, "ledger": None}, stats, 300)
    blob = json.dumps(man)
    assert all(r["text"] not in blob for r in rows)
    assert set(man["items"][0]) == {"id", "stratum", "split", "sha"}
    assert sum(sum(c.values()) for c in man["counts"].values()) == len(rows)


def test_split_is_a_function_of_content_not_of_draw_order() -> None:
    pools, _ = SS.build_pools(_frames(400), set())
    a = {r["sha"]: r["split"] for r in SS.draw(pools, 300, seed=44)}
    b = {r["sha"]: r["split"] for r in SS.draw(pools, 300, seed=7)}
    assert a.keys() & b.keys()
    assert all(a[s] == b[s] for s in a.keys() & b.keys())


def test_load_banned_reads_manifests_and_ledger_and_rejects_bad_ledger(tmp_path) -> None:  # noqa: ANN001
    m = tmp_path / "m.json"
    m.write_text(json.dumps({"items": [{"sha": "aa"}, {"sha": "bb"}]}))
    lg = tmp_path / "l.json"
    lg.write_text(json.dumps({"hashes": ["cc"]}))
    banned, info = SS.load_banned([str(m)], str(lg))
    assert banned == {"aa", "bb", "cc"} and info["ledger"]["hashes"] == 1
    lg.write_text(json.dumps([{"nope": 1}]))
    with pytest.raises(ValueError):
        SS.load_banned([], str(lg))
    lg.write_text(json.dumps({"entries": {"dd": "pilot1"}}))  # the real ledger's shape
    assert SS.load_banned([], str(lg))[0] == {"dd"}
    lg.write_text(json.dumps({"note": "x"}))
    with pytest.raises(ValueError):
        SS.load_banned([], str(lg))


def test_the_committed_ledger_bans_its_own_entries() -> None:
    from engine.labelling.leakage_ledger import LEDGER
    from engine.labelling.textnorm import load_keys

    entries = set(json.loads(LEDGER.read_text(encoding="utf-8"))["entries"])
    banned = SS.load_banned([], str(LEDGER))[0]
    keys = load_keys()
    assert entries and banned == entries | {keys[s] for s in entries}


def test_the_exclusion_step_fails_when_a_non_empty_ledger_excludes_nothing(tmp_path) -> None:  # noqa: ANN001
    """The defect of S28 to S40: the ledger was full, the draw read it, and nothing was excluded."""
    frames = _frames(40)
    pools, _ = SS.build_pools(frames, set())
    seen = [sha for pool in pools.values() for _, _, sha in pool][:7]
    lg = tmp_path / "ledger.json"

    lg.write_text(json.dumps({"entries": dict.fromkeys(seen, "pilot1"), "sealed_count": 0}))
    banned, info = SS.load_banned([], str(lg))
    left, stats = SS.build_pools(frames, banned)
    assert info["ledger"]["hashes"] == 7
    assert sum(s["excluded_as_seen_before"] for s in stats.values()) == 7
    assert not {sha for pool in left.values() for _, _, sha in pool} & set(seen)

    # a full ledger whose hashes are not where the reader looks
    lg.write_text(json.dumps({"entries": {}, "sealed_count": 19683, "items_v2": seen}))
    with pytest.raises(ValueError, match="exclusion list is empty"):
        SS.load_banned([], str(lg))
    # hashes that are read but match nothing in the corpora (another hash function, another normalisation)
    with pytest.raises(ValueError, match="removed 0 items"):
        SS.build_pools(frames, {"0" * 16})
