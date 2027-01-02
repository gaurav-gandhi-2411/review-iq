"""Shared-error check: the statistics see a copycat second reader, and do not see one that is merely accurate. Made-up votes only."""

from __future__ import annotations

import numpy as np
import pytest
from engine.intent import shared_errors as E


def _votes(copycat: bool, n: int = 20_000) -> np.ndarray:
    rng = np.random.default_rng(42)
    truth = rng.random(n) < 0.3

    def reader() -> np.ndarray:
        return np.where(rng.random(n) < 0.85, truth, ~truth)

    judges = [reader() for _ in range(4)]
    second = np.sum(judges, axis=0) >= 2 if copycat else reader()
    return np.array([*judges, second, reader()]).T.astype(int)


def test_a_copycat_is_closer_to_the_judges_and_an_independent_reader_is_not() -> None:
    fake, fair = E.analyse(_votes(True)), E.analyse(_votes(False))
    assert fake["kappa"]["gpt_oss_20b_minus_judges"]["boot95"][0] > 0.05
    assert abs(fair["kappa"]["gpt_oss_20b_minus_judges"]["value"]) < 0.02
    assert fake["swap"]["mean_20b_minus_judge"]["precision"]["boot95"][0] > 0.02
    assert abs(fair["swap"]["mean_20b_minus_judge"]["precision"]["value"]) < 0.02


def test_pair_agreement_on_a_hand_counted_table() -> None:
    votes = np.array([[1, 1]] * 4 + [[0, 0]] * 4 + [[1, 0]] + [[0, 1]] + [[1, 2]])
    pat, count = np.unique(votes, axis=0, return_counts=True)
    got = E.pair_agreement(pat, count[None, :].astype(float), 0, 1)
    assert got["raw"][0] == pytest.approx(0.8)  # the unanswered review does not count
    assert got["kappa"][0] == pytest.approx(0.6)
    assert got["yes_agreement"][0] == pytest.approx(0.8)


def test_majority_needs_enough_votes() -> None:
    v = np.array([[1, 1, 1, 0], [1, 1, 0, 0], [0, 0, 0, 2], [1, 1, 2, 2]])
    assert E.majority(v, [0, 1, 2, 3], 3).tolist() == [E.YES, E.NONE, E.NO, E.NONE]


def test_break_even_is_the_first_count_that_misses_the_mark() -> None:
    assert E.break_even(174, 200) == 15  # 160/200 still meets 0.80
    assert E.break_even(8, 10) == 1
