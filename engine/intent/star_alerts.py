"""Star-baseline comparison, step 2: replay the three alerts day by day (docs/specs/s41-baseline-comparison.md, "Three alerts, one test").

On day d an alert sees only reviews dated d or earlier. Window: days d-29 to d. History: every earlier review of the product. The numbers below are
the registered ones; none is tuned.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, datetime

import numpy as np

WINDOW_DAYS = 30
MIN_HISTORY, MIN_WINDOW = 30, 5
MIN_COUNT = 4
P_MAX = 0.001
MIN_STAR_DROP = 0.5
QUIET_DAYS = 30

Condition = Callable[[np.ndarray, np.ndarray], bool]


def month_of(day: int) -> str:
    return datetime.fromtimestamp(day * 86_400, tz=UTC).strftime("%Y-%m")


def binom_tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p), summed in logs so that large n does not overflow."""
    if k <= 0:
        return 1.0
    log_c = [
        math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in range(k, n + 1)
    ]
    return min(
        1.0,
        sum(
            math.exp(c + i * math.log(p) + (n - i) * math.log1p(-p))
            for i, c in zip(range(k, n + 1), log_c, strict=True)
        ),
    )


def count_spike(history: np.ndarray, window: np.ndarray) -> bool:
    """`history` and `window` are 0/1 per review: listed by our rule, or 1-2 stars."""
    k = int(window.sum())
    if k < MIN_COUNT:
        return False
    share = (int(history.sum()) + 1) / (len(history) + 2)
    return binom_tail(k, len(window), share) < P_MAX


def star_drop(history: np.ndarray, window: np.ndarray) -> bool:
    """`history` and `window` are stars per review. One-sided Welch t-test that the window average is lower."""
    if history.mean() - window.mean() < MIN_STAR_DROP:
        return False
    if history.std() == 0 and window.std() == 0:
        return True  # no spread at all and a real drop: the t statistic is infinite
    from scipy import stats

    return bool(
        stats.ttest_ind(window, history, equal_var=False, alternative="less").pvalue < P_MAX
    )


def replay(
    days: np.ndarray, values: np.ndarray, condition: Condition
) -> tuple[list[int], set[str]]:
    """-> (days on which the alert fires, calendar months in which it could have fired). `days` must be sorted."""
    fires: list[int] = []
    able: set[str] = set()
    quiet_since: int | None = (
        None  # None = ready to fire; otherwise the last day the condition held
    )
    for d in range(int(days[0]), int(days[-1]) + 1):
        lo = int(np.searchsorted(days, d - WINDOW_DAYS + 1, side="left"))
        hi = int(np.searchsorted(days, d, side="right"))
        if lo < MIN_HISTORY or hi - lo < MIN_WINDOW:
            holds = False
        else:
            able.add(month_of(d))
            holds = condition(values[:lo], values[lo:hi])
        if holds:
            if quiet_since is None:
                fires.append(d)
            quiet_since = d
        elif quiet_since is not None and d - quiet_since >= QUIET_DAYS:
            quiet_since = None
    return fires, able


def all_alerts(days: np.ndarray, stars: np.ndarray, listed: np.ndarray) -> dict[str, dict]:
    """The three registered alerts for one product."""
    out = {}
    for name, values, condition in (
        ("samidha", listed.astype(int), count_spike),
        ("low_star_count", (stars <= 2).astype(int), count_spike),
        ("star_average", stars.astype(float), star_drop),
    ):
        fires, able = replay(days, values, condition)
        out[name] = {"fires": fires, "months_able": sorted(able)}
    return out
