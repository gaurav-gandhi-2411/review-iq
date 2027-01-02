"""Star alerts: they never look ahead, they need enough data, and they fire once per episode. Made-up data only."""

from __future__ import annotations

import math

import numpy as np
import pytest
from engine.intent import star_alerts as A


def _series(spike_day: int | None = 200, n_spike: int = 6) -> tuple[np.ndarray, np.ndarray]:
    """One clean review every 2 days for 300 days, plus bad ones on consecutive days."""
    rows = [(d, 0) for d in range(0, 300, 2)]
    if spike_day is not None:
        rows += [(spike_day + i, 1) for i in range(n_spike)]
    rows.sort()
    return np.array([r[0] for r in rows]), np.array([r[1] for r in rows])


def test_binomial_tail_matches_a_direct_sum_and_survives_large_n() -> None:
    direct = sum(math.comb(20, i) * 0.1**i * 0.9 ** (20 - i) for i in range(4, 21))
    assert A.binom_tail(4, 20, 0.1) == pytest.approx(direct)
    assert 0 < A.binom_tail(400, 5000, 0.05) < 1e-10


def test_a_quiet_product_never_fires_and_a_spike_fires_once() -> None:
    assert A.replay(*_series(None), A.count_spike)[0] == []
    fires, _ = A.replay(*_series(), A.count_spike)
    assert len(fires) == 1
    assert 203 <= fires[0] <= 205  # at least 4 bad reviews are needed, so never before the fourth


def test_the_replay_never_looks_ahead() -> None:
    days, bad = _series()
    first = A.replay(days, bad, A.count_spike)[0][0]
    seen = days <= first
    assert A.replay(days[seen], bad[seen], A.count_spike)[0] == [first]
    before = days < first
    assert A.replay(days[before], bad[before], A.count_spike)[0] == []


def test_no_alert_without_enough_history() -> None:
    days, bad = _series(spike_day=40)  # only a handful of reviews are older than the window
    fires, able = A.replay(days, bad, A.count_spike)
    assert fires == []
    assert A.month_of(40) not in able
    assert A.month_of(290) in able


def test_a_second_episode_fires_only_after_thirty_quiet_days() -> None:
    days = np.concatenate([_series(None)[0], np.arange(150, 156), np.arange(250, 258)])
    bad = np.concatenate([np.zeros(150, int), np.ones(14, int)])
    order = np.argsort(days, kind="stable")
    fires, _ = A.replay(days[order], bad[order], A.count_spike)
    assert len(fires) == 2
    assert fires[1] >= 250


def test_star_drop_needs_half_a_star_and_handles_no_spread() -> None:
    assert not A.star_drop(np.full(50, 5.0), np.full(10, 4.6))
    assert A.star_drop(np.full(50, 5.0), np.full(10, 4.0))
    pytest.importorskip("scipy")
    rng = np.random.default_rng(42)
    history = rng.choice([4.0, 5.0], 200)
    assert A.star_drop(history, rng.choice([1.0, 2.0], 12))
    assert not A.star_drop(history, np.array([1.0, 5.0, 5.0, 5.0, 4.0]))
