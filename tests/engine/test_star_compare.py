"""Star comparison: month drawing, the event test and the decision rule. Made-up data only."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest
from engine.intent import star_compare as C

YES = dict.fromkeys(C.JUDGES, "yes")
NO = dict.fromkeys(C.JUDGES, "no")


def _day(text: str) -> int:
    return int(datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=UTC).timestamp()) // 86_400


def test_month_days_cover_leap_years_and_december() -> None:
    assert C.month_days("2012-02") == (_day("2012-02-01"), _day("2012-02-29"))
    assert C.month_days("2011-12") == (_day("2011-12-01"), _day("2011-12-31"))


def test_fisher_matches_known_values_and_scipy() -> None:
    assert C.fisher_greater(3, 4, 1, 4) == pytest.approx(17 / 70)  # the tea-tasting table
    assert C.fisher_greater(0, 10, 3, 10) == pytest.approx(1.0)
    stats = pytest.importorskip("scipy.stats")
    for a, n, b, m in ((6, 30, 1, 25), (12, 40, 2, 25), (4, 8, 0, 25), (5, 40, 5, 25)):
        want = stats.fisher_exact([[a, n - a], [b, m - b]], alternative="greater").pvalue
        assert C.fisher_greater(a, n, b, m) == pytest.approx(want)


def test_an_event_needs_four_problems_a_low_p_and_an_earlier_sample() -> None:
    assert C.is_event(8, 20, 0, 25)
    assert not C.is_event(3, 3, 0, 25)
    assert not C.is_event(8, 20, 8, 25)
    assert not C.is_event(8, 20, 0, 0)


def test_three_of_four_judges_confirm_and_a_missing_vote_is_not_a_yes() -> None:
    assert C.confirmed({**YES, "gemma2_9b": "no"})
    assert C.confirmed({**YES, "gemma2_9b": None})
    assert not C.confirmed({**YES, "gemma2_9b": "no", "qwen3_8b": None})


def test_an_alert_counts_from_thirty_days_before_to_the_last_day() -> None:
    first, last = C.month_days("2011-05")
    assert C.first_catch([first - 31, last + 1], "2011-05") is None
    assert C.first_catch([last, first - 30], "2011-05") == first - 30


def test_neighbouring_event_months_are_counted_within_one_product() -> None:
    months = [("A", "2010-12"), ("A", "2011-01"), ("A", "2011-03"), ("B", "2011-02")]
    assert C.neighbour_pairs([{"product": p, "month": m} for p, m in months]) == 1


def test_month_sampling_takes_twenty_per_group_and_fills_the_shortfall() -> None:
    months = [
        {"product": f"{g}{i:03d}", "month": "2011-05", "group": g}
        for g, n in (("samidha_only", 7), ("stars_only", 50), ("both", 50))
        for i in range(n)
    ]
    got = C.pick_alert_months(months, np.random.default_rng(62))
    sizes = {g: sum(m["group"] == g for m in got) for g in C.GROUPS}
    assert len(got) == len({m["product"] for m in got}) == 60
    assert sizes["samidha_only"] == 7
    assert min(sizes["stars_only"], sizes["both"]) >= 20
    assert C.pick_alert_months(months[:57], np.random.default_rng(62)) == months[:57]


def _product(name: str, spike: str | None, spike_stars: int) -> tuple[list[dict], set[str]]:
    """One 5-star review every second day for 400 days; optionally six listed reviews on a row of days."""
    start = _day("2010-01-01")
    rows = [(start + d, 5, False) for d in range(0, 400, 2)]
    if spike:
        rows += [(_day(spike) + i, spike_stars, True) for i in range(6)]
    items = [
        {"id": f"{name}-{k:04d}", "product": name, "day": d, "stars": s}
        for k, (d, s, _) in enumerate(rows)
    ]
    return items, {i["id"] for i, r in zip(items, rows, strict=True) if r[2]}


def test_draw_then_score_end_to_end() -> None:
    pytest.importorskip("scipy")
    parts = [
        _product("P-high", "2010-10-05", 4),  # problems written in 4-star reviews
        _product("P-low", "2010-10-05", 1),
        _product("P-calm", None, 5),
    ]
    items = [i for p in parts for i in p[0]]
    listed = set().union(*(p[1] for p in parts))
    drawn = C.draw(items, listed)
    assert drawn == C.draw(items, listed)
    group = {m["product"]: m["group"] for m in drawn["alert_months"]}
    assert group == {"P-high": "samidha_only", "P-low": "both"}
    assert sum(m["group"] == "quiet" for m in drawn["chosen"]) == C.N_QUIET
    day = {i["id"]: i["day"] for i in items}
    for m in drawn["chosen"]:
        first, last = C.month_days(m["month"])
        assert len(m["in_month"]) <= C.MAX_IN_MONTH and len(m["earlier"]) <= C.MAX_EARLIER
        assert all(first <= day[i] <= last for i in m["in_month"])
        assert all(day[i] < first for i in m["earlier"])

    votes = {i["id"]: (YES if i["id"] in listed else NO) for i in items}
    res = C.score(drawn, votes, {i["id"]: i["stars"] for i in items})
    assert res["alerts"]["samidha"]["events_caught"] == 2
    assert res["alerts"]["low_star_count"]["events_caught"] == 1
    assert res["only_samidha"] == {
        "events": 1,
        "confirmed_problems": 6,
        "of_which_in_4_5_star_reviews": 6,
    }
    assert res["only_stars"]["events"] == 0
    assert res["lead_time"]["low_star_count"]["same_day"] == 1
    assert res["rule"]["b_as_many_events_as_low_star_count"]
    assert not res["SUPPORTED"]  # two events are too few to tell

    wrong = C.score(drawn, dict.fromkeys(votes, NO), {i["id"]: i["stars"] for i in items})
    assert wrong["alerts"]["samidha"]["false_alerts_weighted"] == 2
    assert not wrong["rule"]["c_false_alert_ratio_at_most_1_5"]  # two against one is over 1.5
    assert C.score(drawn, votes, {i["id"]: i["stars"] for i in items}, skip=("P-high",))["only_samidha"]["events"] == 0  # fmt: skip


def _hand_made(n_only: int, n_both: int, sampled_both: int) -> tuple[dict, dict, dict]:
    """Every month is a real event. `n_both` 'both' months exist and only some are labelled, so weights matter."""
    first = C.month_days("2011-05")[0]
    alerts, months, chosen, votes, stars = {}, [], [], {}, {}
    for g, n, keep in (("samidha_only", n_only, n_only), ("both", n_both, sampled_both)):
        for i in range(n):
            p = f"{g}{i}"
            star = [first + 5] if g == "both" else []
            alerts[p] = {
                "months_able": 10,
                "fires": {"samidha": [first + 2], "low_star_count": star, "star_average": []},
            }
            m = {"product": p, "month": "2011-05", "group": g}
            months.append(dict(m))
            if i < keep:
                m["in_month"] = [f"{p}-m{j}" for j in range(8)]
                m["earlier"] = [f"{p}-e{j}" for j in range(25)]
                votes |= dict.fromkeys(m["in_month"], YES) | dict.fromkeys(m["earlier"], NO)
                stars |= dict.fromkeys(m["in_month"] + m["earlier"], 5)
                chosen.append(m)
    return {"alerts": alerts, "alert_months": months, "n_quiet_by_product": {}, "chosen": chosen}, votes, stars  # fmt: skip


def test_strict_needs_all_four_judges_and_the_default_is_unchanged() -> None:
    three = {**YES, "gemma2_9b": "no"}
    assert C.confirmed(three) and not C.confirmed(three, C.STRICT_AGREE)
    assert C.confirmed(YES, C.STRICT_AGREE)
    drawn, votes, stars = _hand_made(5, 30, 15)
    votes = {
        i: (three if v == YES else v) for i, v in votes.items()
    }  # every problem has one dissent
    assert C.score(drawn, votes, stars)["alerts"]["samidha"]["events_caught"] == 20
    assert (
        C.score(drawn, votes, stars, min_agree=C.STRICT_AGREE)["alerts"]["samidha"]["events_caught"]
        == 0
    )


def test_bootstrap_is_seeded_and_brackets_the_point_estimate() -> None:
    drawn, votes, stars = _hand_made(5, 30, 15)
    # half of the 'both' months are not events, so resampling has something to vary
    for m in drawn["chosen"]:
        if m["group"] == "both" and int(m["product"].removeprefix("both")) % 2:
            votes |= dict.fromkeys(m["in_month"], NO)
    point = C.score(drawn, votes, stars)["alerts"]
    a = C.bootstrap(drawn, votes, stars, n=200)
    assert a == C.bootstrap(drawn, votes, stars, n=200)
    for name in C.ALERTS:
        iv = a[f"{name}.events_caught_weighted"]
        assert iv["p2_5"] <= point[name]["events_caught_weighted"] <= iv["p97_5"]
    only = a["only_samidha.events"]
    assert (
        only["p2_5"] == only["p97_5"] == 5
    )  # the five 'Samidha only' months are all labelled, all events
    assert a["samidha_minus_low_star_count.events_caught"]["p2_5"] == 5


def test_the_rule_needs_five_events_stars_miss_and_twenty_in_all() -> None:
    ok = C.score(*_hand_made(5, 30, 15))
    assert ok["SUPPORTED"]
    assert ok["alerts"]["low_star_count"]["events_caught"] == 15
    assert ok["alerts"]["low_star_count"]["events_caught_weighted"] == 30
    assert ok["lead_time"]["low_star_count"]["median_days_samidha_earlier"] == 3
    assert not C.score(*_hand_made(4, 30, 20))["SUPPORTED"]
    assert not C.score(*_hand_made(5, 30, 14))["SUPPORTED"]
