"""S41 validation re-derivation: the early-stopping bound really bounds, the replayed loop is the training loop, results reproduce."""

from __future__ import annotations

import json
import random

import numpy as np
import pytest
from engine.intent import s41_rescore as S


def test_no_removed_review_moves_macro_f1_outside_the_bound() -> None:
    pytest.importorskip("sklearn")  # not in the CI environment: runs locally only
    from engine.intent import s41_validation as V
    from engine.metrics import macro_f1

    rng = np.random.default_rng(42)
    for _ in range(150):
        n = {
            "a": int(rng.integers(3, 40)),
            "b": int(rng.integers(2, 9)),
            "c": int(rng.integers(2, 20)),
        }
        y = np.repeat([0, 1, 2], list(n.values()))
        p = np.where(rng.random(len(y)) < 0.7, y, rng.integers(0, 3, len(y)))
        full = float(macro_f1(y, p))
        j = int(rng.integers(len(y)))
        change = float(macro_f1(np.delete(y, j), np.delete(p, j))) - full
        low, high = V.f1_change(n, "abc"[y[j]], full)
        assert low - 1e-9 <= change <= high + 1e-9


def _loop(scores: list[float], patience: int) -> tuple[int, bool]:
    """`engine.intent.train.fit`'s early stopping, on given scores."""
    best, bad, kept = -1.0, 0, 0
    for e, s in enumerate(scores):
        if s > best:
            best, bad, kept = s, 0, e
        else:
            bad += 1
            if bad >= patience:
                return kept + 1, False
    return kept + 1, True


def test_every_outcome_inside_the_bounds_is_listed() -> None:
    pytest.importorskip("sklearn")  # not in the CI environment: runs locally only
    from engine.intent import s41_validation as V

    rng = random.Random(42)
    for _ in range(300):
        old = [round(rng.uniform(0.5, 0.8), 4) for _ in range(8)]
        zero, eps = [0.0] * 8, [0.03] * 8
        assert V.paths(old, zero, zero, 3) == {_loop(old, 3)}
        moved = [s + rng.uniform(-0.03, 0.03) for s in old]
        assert _loop(moved, 3) in V.paths(old, [-e for e in eps], eps, 3)


def test_committed_results_reproduce_the_published_choices() -> None:
    v = json.loads((S.R / "s41_rescore/validation.json").read_text(encoding="utf-8"))
    assert v["served"]["reproduces"] and v["run4_a16"]["selection_reproduces"]
    assert v["safety_operating_point"]["reproduces"]
    t = json.loads((S.R / "s41_rescore/validation_sets.json").read_text(encoding="utf-8"))
    assert t["amendment16"]["reproduces"] and t["s40_list"]["reproduces"]
    assert (len(v["removed"]["scale_val"]), len(v["removed"]["safety_val"])) == (2, 22)
