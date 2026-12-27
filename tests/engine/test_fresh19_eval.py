"""Amendment 19 scorer on made-up data: the rule, both verdicts, the paired intervals and the input checks."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("sklearn")
from engine.intent import fresh19_eval as E  # noqa: E402


def _data(counts: dict[tuple[str, str | None, float, bool], int]) -> tuple:
    """{(block, gold, p, 20b says yes): how many} -> evaluate() arguments."""
    items, gold, p, llm = [], {}, [], {}
    for (block, g, prob, yes), n in counts.items():
        for _ in range(n):
            i = f"x{len(items)}"
            items.append({"id": i, "sha": i, "block": block, "category": "food"})
            if g:
                gold[i] = g
            p.append(prob)
            llm[i] = {"ans": {"needs_action": {"label": "yes" if yes else "no"}}}
    return items, gold, np.array(p), llm


BASE = {
    ("N", "yes", 0.9, True): 250, ("N", "yes", 0.9, False): 50, ("N", "no", 0.9, True): 30, ("N", "no", 0.1, True): 40, ("N", "no", 0.1, False): 600,
    ("S", "yes", 0.6, True): 200, ("S", "yes", 0.1, True): 110, ("S", "no", 0.6, True): 30, ("S", "no", 0.6, False): 90, ("S", "no", 0.1, False): 900,
}  # fmt: skip


def test_a_review_needs_both_models() -> None:
    f = E.arm_flags(np.array([0.5, 0.49, 0.96, 0.96]), np.array([True, True, False, True]))
    assert f["two_model"].tolist() == [True, False, False, True]
    assert f["model_0_50"].tolist() == [True, False, True, True]
    assert f["model_0_95"].tolist() == [False, False, True, True]
    assert f["gpt_oss_20b"].tolist() == [True, True, False, True]


def test_known_counts_give_the_known_table_and_pass() -> None:
    res = E.evaluate(*_data(BASE), excluded=set())
    n, s = (res["blocks"][b]["arms"]["two_model"] for b in "NS")
    assert (n["precision"]["k"], n["precision"]["n"], n["recall"]["n"]) == (250, 280, 300)
    assert (s["precision"]["k"], s["precision"]["n"], s["recall"]["n"]) == (200, 230, 310)
    assert res["verdict"]["PASS"] and res["verdict"]["strict_PASS"] and res["verdict"]["firm"]
    assert res["blocks"]["S"]["share_sent_to_llm"]["two_model"] == round(320 / 1330, 4)


def test_judge_disagreements_can_fail_the_strict_version_alone() -> None:
    res = E.evaluate(*_data({**BASE, ("S", None, 0.9, True): 40}), excluded=set())
    assert res["verdict"]["PASS"] and not res["verdict"]["strict_PASS"]


@pytest.mark.parametrize(
    "extra", [{("S", "no", 0.9, True): 60}, {("S", "yes", 0.1, False): 200}, {("N", "no", 0.9, True): 90}, {("N", "yes", 0.1, False): 200}]
)  # fmt: skip
def test_missing_any_one_mark_fails(extra: dict) -> None:
    counts = dict(BASE)
    for k, v in extra.items():
        counts[k] = counts.get(k, 0) + v
    assert not E.evaluate(*_data(counts), excluded=set())["verdict"]["PASS"]


def test_excluded_items_leave_every_count_and_topups_join_their_block() -> None:
    items, gold, p, llm = _data({**BASE, ("S2", "yes", 0.9, True): 10})
    drop = {items[0]["sha"]}
    res = E.evaluate(items, gold, p, llm, drop)
    assert res["excluded_by_ledger"] == 1
    assert res["blocks"]["N"]["arms"]["two_model"]["precision"]["k"] == 249
    assert res["blocks"]["S"]["arms"]["two_model"]["precision"]["k"] == 210


def test_paired_differences_match_a_plain_item_bootstrap() -> None:
    items, gold, p, llm = _data(BASE)
    ix = [k for k, r in enumerate(items) if r["block"] == "S"]
    g = [gold.get(items[k]["id"]) for k in ix]
    yes20 = np.array([llm[items[k]["id"]]["ans"]["needs_action"]["label"] == "yes" for k in ix])
    f = E.arm_flags(p[ix], yes20)
    got = E.paired(f, g)["two_model_minus_gpt_oss_20b"]["recall"]
    pos = np.array([x == "yes" for x in g])
    rng = np.random.default_rng(7)
    a, b = f["two_model"], f["gpt_oss_20b"]
    boots = []
    for _ in range(2000):
        j = rng.integers(0, len(g), len(g))
        boots.append(((a[j] & pos[j]).sum() - (b[j] & pos[j]).sum()) / pos[j].sum())
    assert got["delta"] == round(200 / 310 - 1, 4)
    assert np.allclose(got["boot95"], np.percentile(boots, [2.5, 97.5]), atol=0.01)


def test_a_wrong_model_or_build_is_refused() -> None:
    run2 = {"model_sha256": E.MODEL_SHA256}
    good = {"ollama_sha256": E.PINNED_SHA256, "tags": [{"digest": E.LLM_DIGEST}]}
    E.check_inputs(run2, good)
    for bad in (
        {**good, "ollama_sha256": "x"},
        {**good, "tags": [{"digest": "x"}]},
        {**good, "tags": []},
    ):
        with pytest.raises(SystemExit):
            E.check_inputs(run2, bad)
    with pytest.raises(SystemExit):
        E.check_inputs({"model_sha256": "0"}, good)
