"""The daily-list threshold rule and its metrics, on hand-made data."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("sklearn")

from engine.intent import daily_list as D  # noqa: E402


def test_measure_counts_no_consensus_in_list_size_but_not_in_precision() -> None:
    p = np.array([0.9, 0.9, 0.9, 0.9, 0.2, 0.2])
    m = D.measure_set(p, ["yes", "yes", "no", None, "yes", "no"], 0.5)
    assert (m["precision"]["k"], m["precision"]["n"]) == (2, 3)
    assert (m["precision_no_consensus_as_wrong"]["k"], m["precision_no_consensus_as_wrong"]["n"]) == (2, 4)  # fmt: skip
    assert (m["recall"]["k"], m["recall"]["n"]) == (2, 3)
    assert m["listed"] == 4
    assert m["list_per_1000"] == pytest.approx(666.7)


def test_hindsight_searches_thresholds_between_grid_values() -> None:
    # precision 0.80 is only reached between the grid values 0.90 and 0.91
    p = np.array([0.905] * 4 + [0.905, 0.9049, 0.9049])
    gold = ["yes"] * 4 + ["no"] * 3
    best = D.hindsight(p, gold)["best_at_precision_0_80"]
    assert (best["tau"], best["precision"]["k"], best["precision"]["n"]) == (0.905, 4, 5)


def test_cell_weights_undo_oversampling() -> None:
    # "word" cell is 10 percent of the population but half of the sample
    w = D.cell_weights(["word"] * 2 + ["plain"] * 2, {"word": 0.1, "plain": 0.9})
    assert w.tolist() == pytest.approx([0.05, 0.05, 0.45, 0.45])
    prec, rec = D.precision_recall(
        np.array([True, False, True, False]), np.array([True, True, False, False]), w
    )
    assert prec == pytest.approx(0.05 / 0.50)
    assert rec == pytest.approx(0.5)


def test_cell_weights_refuse_an_empty_cell() -> None:
    with pytest.raises(ValueError, match="no validation item"):
        D.cell_weights(["plain"], {"word": 0.1, "plain": 0.9})


def test_choose_takes_smallest_stable_threshold() -> None:
    # negatives sit at 0.30, positives at 0.95: every tau above 0.30 is perfect
    p = np.array([0.30] * 50 + [0.95] * 20)
    g = np.array([False] * 50 + [True] * 20)
    res = D.choose((p, g), (p, g, np.ones(70)))
    assert res["reachable_on_validation"] is True
    assert res["tau"] == 0.31


def test_choose_reports_unreachable_and_falls_back_to_best_useful_precision() -> None:
    # positives and negatives overlap: precision never reaches 0.80
    p = np.array([0.9] * 20 + [0.9] * 20 + [0.2] * 60)
    g = np.array([True] * 20 + [False] * 20 + [False] * 60)
    res = D.choose((p, g), (p, g, np.ones(100)))
    assert res["reachable_on_validation"] is False
    assert res["at_tau"]["recall_s4"] >= D.RECALL_MIN["stars_4_5"]
    assert res["at_tau"]["precision_s4"] == 0.5


@pytest.mark.parametrize(
    ("prec_o", "prec_s", "rec_o", "rec_s", "passed", "firm"),
    [
        ((90, 100), (90, 100), 0.7, 0.6, True, True),
        ((82, 100), (82, 100), 0.7, 0.6, True, False),
        ((90, 100), (79, 100), 0.7, 0.6, False, False),
        ((90, 100), (90, 100), 0.7, 0.49, False, False),
        ((90, 100), (90, 100), 0.59, 0.6, False, False),
    ],
)
def test_verdict(prec_o, prec_s, rec_o, rec_s, passed, firm) -> None:
    def m(prec, rec):
        return {"precision": D.rate(*prec), "recall": {"rate": rec}}

    v = D.verdict(m(prec_o, rec_o), m(prec_s, rec_s))
    assert (v["PASS"], v["firm"]) == (passed, firm)
