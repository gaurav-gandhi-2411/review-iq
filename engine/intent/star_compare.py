"""Star-baseline comparison, steps 3 to 5: alerts and candidate months, panel votes, score (docs/specs/s41-baseline-comparison.md).

    python -m engine.intent.star_compare draw   --llm20 <dir with shards/, status.json> --llm-items <items.jsonl> \
        --texts <items.jsonl> --panel-dir <private dir> --out reports/intent/star_baseline/candidates.json
    python -m engine.intent.star_compare votes  --judges <merged judges dir> --out reports/intent/star_baseline/votes.json
    python -m engine.intent.star_compare score  --out reports/intent/star_baseline/result.json

`draw` and `score` each refuse to run twice. Everything written to the repository is ids, dates, stars and votes, never review text.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median

import numpy as np
from eval.wilson import wilson_ci

from engine.intent.star_alerts import all_alerts, month_of
from engine.intent.star_baseline_flags import MANIFEST

OUT = Path("reports/intent/star_baseline")
ALERTS = ("samidha", "low_star_count", "star_average")
STAR_ALERTS = ALERTS[1:]
GROUPS = ("samidha_only", "stars_only", "both")
MAX_ALERT_MONTHS, PER_GROUP, N_QUIET, MIN_QUIET_REVIEWS = 60, 20, 30, 10
MAX_IN_MONTH, MAX_EARLIER = 40, 25
SEED_QUIET, SEED_MONTHS, SEED_IN_MONTH, SEED_EARLIER = 61, 62, 63, 64
MIN_CONFIRMED, P_EVENT, LEAD_DAYS = 4, 0.01, 30
MIN_EVENTS, MIN_ONLY_SAMIDHA, MAX_FALSE_RATIO = 20, 5, 1.5
NAMED_BEFORE = ("B000084ETV", "B001M08YZA", "B002FJM9SU")  # named in the S40 proposal
JUDGES = ("llama31_8b", "qwen3_8b", "gemma2_9b", "mistral_7b")
MIN_AGREE = 3


def month_days(month: str) -> tuple[int, int]:
    """First and last day of a calendar month, as days since 1970."""
    first = datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=UTC)
    after = (first + timedelta(days=32)).replace(day=1)
    epoch = datetime(1970, 1, 1, tzinfo=UTC)
    return (first - epoch).days, (after - epoch).days - 1


def group_of(fired: set[str]) -> str:
    if "samidha" not in fired:
        return "stars_only"
    return "both" if fired & set(STAR_ALERTS) else "samidha_only"


def _pick(pool: list, k: int, rng: np.random.Generator) -> list:
    if len(pool) <= k:
        return list(pool)
    return [pool[i] for i in sorted(rng.choice(len(pool), size=k, replace=False))]


def pick_alert_months(months: list[dict], rng: np.random.Generator) -> list[dict]:
    """All of them up to 60; otherwise 20 per group, and any shortfall filled at random from what is left."""
    if len(months) <= MAX_ALERT_MONTHS:
        return list(months)
    chosen: list[dict] = []
    for g in GROUPS:
        chosen += _pick([m for m in months if m["group"] == g], PER_GROUP, rng)
    left = [m for m in months if m not in chosen]
    return chosen + _pick(left, MAX_ALERT_MONTHS - len(chosen), rng)


def draw(items: list[dict], listed: set[str]) -> dict:
    """Alerts for every product, then the candidate months and the reviews the panel reads."""
    by_product: dict[str, list[dict]] = defaultdict(list)
    for r in items:
        by_product[r["product"]].append(r)
    alerts, alert_months, quiet = {}, [], []
    for product in sorted(by_product):
        rows = sorted(by_product[product], key=lambda r: (r["day"], r["id"]))
        by_product[product] = rows
        a = all_alerts(
            np.array([r["day"] for r in rows]),
            np.array([r["stars"] for r in rows]),
            np.array([r["id"] in listed for r in rows]),
        )
        able = a["samidha"]["months_able"]  # depends on dates only, so the same for all three
        alerts[product] = {"months_able": len(able), "fires": {k: a[k]["fires"] for k in ALERTS}}
        fired: dict[str, set[str]] = defaultdict(set)
        for name in ALERTS:
            for d in a[name]["fires"]:
                fired[month_of(d)].add(name)
        for m, n in sorted(Counter(month_of(r["day"]) for r in rows).items()):
            if m in fired:
                alert_months.append({"product": product, "month": m, "group": group_of(fired[m])})
            elif n >= MIN_QUIET_REVIEWS:
                quiet.append({"product": product, "month": m, "group": "quiet"})
        if missing := set(fired) - {month_of(r["day"]) for r in rows}:
            alert_months += [
                {"product": product, "month": m, "group": group_of(fired[m])}
                for m in sorted(missing)
            ]
    chosen = pick_alert_months(alert_months, np.random.default_rng(SEED_MONTHS))
    chosen += _pick(quiet, N_QUIET, np.random.default_rng(SEED_QUIET))
    chosen.sort(key=lambda m: (m["product"], m["month"]))
    in_rng, early_rng = np.random.default_rng(SEED_IN_MONTH), np.random.default_rng(SEED_EARLIER)
    for m in chosen:
        first, last = month_days(m["month"])
        rows = by_product[m["product"]]
        m["in_month"] = _pick([r["id"] for r in rows if first <= r["day"] <= last], MAX_IN_MONTH, in_rng)  # fmt: skip
        m["earlier"] = _pick([r["id"] for r in rows if r["day"] < first], MAX_EARLIER, early_rng)
    return {
        "alerts": alerts,
        "alert_months": alert_months,
        "n_quiet_by_product": dict(sorted(Counter(m["product"] for m in quiet).items())),
        "chosen": chosen,
    }


def fisher_greater(a: int, n: int, b: int, m: int) -> float:
    """One-sided Fisher exact p that a/n is higher than b/m."""
    k = a + b
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(a, min(n, k) + 1)) / math.comb(
        n + m, k
    )


def confirmed(votes: dict[str, str | None], min_agree: int = MIN_AGREE) -> bool:
    return sum(votes[j] == "yes" for j in JUDGES) >= min_agree


def is_event(a: int, n: int, b: int, m: int) -> bool:
    return a >= MIN_CONFIRMED and m > 0 and fisher_greater(a, n, b, m) < P_EVENT


def first_catch(fires: list[int], month: str) -> int | None:
    first, last = month_days(month)
    return min((d for d in fires if first - LEAD_DAYS <= d <= last), default=None)


def neighbour_pairs(events: list[dict]) -> int:
    """Event months that directly follow another event month of the same product: perhaps one long problem."""
    months = {(e["product"], e["month"]) for e in events}
    return sum((p, month_of(month_days(m)[1] + 1)) in months for p, m in months)


def _lead(events: list[dict], star: str) -> dict:
    """Days by which Samidha is earlier (positive) than one star alert, on events both catch."""
    gaps = [
        e["first"][star] - e["first"]["samidha"]
        for e in events
        if e["first"][star] is not None and e["first"]["samidha"] is not None
    ]
    return {
        "n_both": len(gaps),
        "median_days_samidha_earlier": median(gaps) if gaps else None,
        "samidha_earlier": sum(g > 0 for g in gaps),
        "same_day": sum(g == 0 for g in gaps),
        "samidha_later": sum(g < 0 for g in gaps),
    }


def score(
    drawn: dict, votes: dict, stars: dict[str, int], skip: tuple[str, ...] = (), min_agree: int = MIN_AGREE
) -> dict:  # fmt: skip
    population = Counter(m["group"] for m in drawn["alert_months"] if m["product"] not in skip)
    population["quiet"] = sum(n for p, n in drawn["n_quiet_by_product"].items() if p not in skip)
    months = [m for m in drawn["chosen"] if m["product"] not in skip]
    labelled = Counter(m["group"] for m in months)
    weight = {g: population[g] / n for g, n in labelled.items()}
    rows = []
    for m in months:
        yes = [i for i in m["in_month"] if confirmed(votes[i], min_agree)]
        before = sum(confirmed(votes[i], min_agree) for i in m["earlier"])
        fires = drawn["alerts"][m["product"]]["fires"]
        rows.append(
            {
                "product": m["product"], "month": m["month"], "group": m["group"],
                "confirmed": len(yes), "labelled": len(m["in_month"]),
                "earlier_confirmed": before, "earlier_labelled": len(m["earlier"]),
                "event": is_event(len(yes), len(m["in_month"]), before, len(m["earlier"])),
                "confirmed_in_4_5_stars": sum(stars[i] >= 4 for i in yes),
                "first": {a: first_catch(fires[a], m["month"]) for a in ALERTS},
                "fired_in_month": {a: sum(month_of(d) == m["month"] for d in fires[a]) for a in ALERTS},
            }
        )  # fmt: skip
    events = [r for r in rows if r["event"]]
    able = sum(v["months_able"] for p, v in drawn["alerts"].items() if p not in skip)
    per_alert = {}
    for a in ALERTS:
        k = sum(e["first"][a] is not None for e in events)
        # Totals are weighted back to all ALERT months; quiet months only estimate what every alert misses.
        total = sum(weight[e["group"]] for e in events if e["first"][a] is not None and e["group"] != "quiet")  # fmt: skip
        false = sum(weight[r["group"]] * r["fired_in_month"][a] for r in rows if not r["event"])
        per_alert[a] = {
            "events_caught": k,
            "events": len(events),
            "wilson95": [round(x, 4) for x in wilson_ci(k / len(events), len(events))] if events else None,
            "events_caught_weighted": round(total, 2),
            "false_alerts_labelled": sum(r["fired_in_month"][a] for r in rows if not r["event"]),
            "false_alerts_weighted": round(false, 2),
            "false_alerts_per_product_month": false / able if able else None,
        }  # fmt: skip

    def only(caught: tuple[str, ...], missed: tuple[str, ...]) -> dict:
        found = [
            e
            for e in events
            if any(e["first"][a] is not None for a in caught)
            and all(e["first"][a] is None for a in missed)
        ]
        return {
            "events": len(found),
            "confirmed_problems": sum(e["confirmed"] for e in found),
            "of_which_in_4_5_star_reviews": sum(e["confirmed_in_4_5_stars"] for e in found),
        }

    samidha, count = per_alert["samidha"], per_alert["low_star_count"]
    only_samidha = only(("samidha",), STAR_ALERTS)
    quiet_events = sum(e["group"] == "quiet" for e in events)
    rule = {
        "a_five_events_stars_miss": only_samidha["events"] >= MIN_ONLY_SAMIDHA,
        "b_as_many_events_as_low_star_count": samidha["events_caught_weighted"] >= count["events_caught_weighted"],
        "c_false_alert_ratio_at_most_1_5": samidha["false_alerts_weighted"] <= MAX_FALSE_RATIO * count["false_alerts_weighted"],
        "enough_events_to_tell": len(events) >= MIN_EVENTS,
    }  # fmt: skip
    return {
        "products": len([p for p in drawn["alerts"] if p not in skip]),
        "product_months_able": able,
        "months_in_population": dict(population),
        "months_labelled": dict(labelled),
        "events_by_group": dict(Counter(e["group"] for e in events)),
        "neighbouring_event_pairs": neighbour_pairs(events),
        "alerts": per_alert,
        "lead_time": {s: _lead(events, s) for s in STAR_ALERTS},
        "only_samidha": only_samidha,
        "only_stars": only(STAR_ALERTS, ("samidha",)),
        "quiet_months": {
            "events": quiet_events,
            "labelled": labelled["quiet"],
            "estimated_events_in_all_quiet_months": round(quiet_events * weight.get("quiet", 0), 1),
        },
        "rule": rule,
        "SUPPORTED": all(rule.values()),
        "months": rows,
    }


N_BOOT, SEED_BOOT, STRICT_AGREE = 2000, 65, 4  # S42, report only: fixed before any panel label


def bootstrap(
    drawn: dict, votes: dict, stars: dict[str, int], skip: tuple[str, ...] = (),
    min_agree: int = MIN_AGREE, n: int = N_BOOT, seed: int = SEED_BOOT,
) -> dict:  # fmt: skip
    """Report only, never the decision: 95 percent percentile intervals from resampling the labelled months
    with replacement inside their own group, so every group keeps its labelled count and its weight."""
    rng = np.random.default_rng(seed)
    by_group: dict[str, list[dict]] = defaultdict(list)
    for m in drawn["chosen"]:
        if m["product"] not in skip:
            by_group[m["group"]].append(m)
    samples: dict[str, list[float]] = defaultdict(list)
    for _ in range(n):
        chosen = [ms[i] for g in sorted(by_group) for ms in [by_group[g]] for i in rng.integers(0, len(ms), len(ms))]  # fmt: skip
        r = score({**drawn, "chosen": chosen}, votes, stars, skip, min_agree)
        al = r["alerts"]
        for a in ALERTS:
            samples[f"{a}.events_caught"].append(al[a]["events_caught"])
            samples[f"{a}.events_caught_weighted"].append(al[a]["events_caught_weighted"])
            samples[f"{a}.false_alerts_per_product_month"].append(
                al[a]["false_alerts_per_product_month"] or 0.0
            )
        for s in STAR_ALERTS:
            samples[f"samidha_minus_{s}.events_caught"].append(al["samidha"]["events_caught"] - al[s]["events_caught"])  # fmt: skip
            samples[f"samidha_minus_{s}.events_caught_weighted"].append(
                al["samidha"]["events_caught_weighted"] - al[s]["events_caught_weighted"]
            )
            if (lead := r["lead_time"][s]["median_days_samidha_earlier"]) is not None:
                samples[f"lead_days_vs_{s}.median"].append(lead)
        samples["only_samidha.events"].append(r["only_samidha"]["events"])
        samples["only_stars.events"].append(r["only_stars"]["events"])
    return {
        k: {
            "p2_5": float(np.percentile(v, 2.5)),
            "p97_5": float(np.percentile(v, 97.5)),
            "resamples": len(v),
        }
        for k, v in sorted(samples.items())
    }


def read_manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["items"]


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").split("\n") if x]


def _write_once(path: Path, body: dict) -> None:
    if path.exists():
        raise SystemExit(f"{path} exists: this step is computed once")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")


def run_draw(a: argparse.Namespace) -> None:
    from engine.intent.fresh18_eval import says_yes
    from engine.intent.fresh19_eval import LLM_DIGEST
    from engine.labelling.panel_pin import PINNED_SHA256

    if a.out.exists():
        raise SystemExit(f"{a.out} exists: the alerts are computed once")
    status = json.loads((a.llm20 / "status.json").read_text(encoding="utf-8"))
    digests = [t.get("digest") for t in status.get("tags", [])]
    if status.get("ollama_sha256") != PINNED_SHA256 or digests != [LLM_DIGEST]:
        raise SystemExit("gpt-oss-20b did not run on the Amendment 19 build and model file")
    asked = {r["id"] for r in _jsonl(a.llm_items)}
    answers = {r["id"]: r for f in sorted((a.llm20 / "shards").glob("*.jsonl")) for r in _jsonl(f)}
    if set(answers) != asked:
        raise SystemExit("gpt-oss-20b answers do not match the flagged reviews")
    items = read_manifest()
    drawn = draw(items, {i for i, r in answers.items() if says_yes(r)})
    _write_once(a.out, {"spec": "docs/specs/s41-baseline-comparison.md", **drawn})
    need = {i for m in drawn["chosen"] for i in m["in_month"] + m["earlier"]}
    a.panel_dir.mkdir(parents=True, exist_ok=True)
    extra = {"category": "food", "stratum": "food", "split": "test"}
    with (a.panel_dir / "star19_panel.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(
            json.dumps({**r, **extra}, ensure_ascii=False) + "\n"
            for r in _jsonl(a.texts)
            if r["id"] in need
        )
    print(json.dumps({"months": len(drawn["chosen"]), "reviews_for_panel": len(need)}))


def run_votes(a: argparse.Namespace) -> None:
    drawn = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    need = sorted({i for m in drawn["chosen"] for i in m["in_month"] + m["earlier"]})
    by_judge = {j: {r["id"]: r for r in _jsonl(a.judges / f"{j}.jsonl")} for j in JUDGES}
    for j, rows in by_judge.items():
        if set(rows) != set(need):
            raise SystemExit(f"{j} did not label exactly the drawn reviews")
    votes = {i: {j: (by_judge[j][i]["text"] or {}).get("needs_action") for j in JUDGES} for i in need}  # fmt: skip
    _write_once(a.out, {"votes": votes})
    print(json.dumps({"reviews": len(votes)}))


def run_score(a: argparse.Namespace) -> None:
    drawn = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    votes = json.loads((OUT / "votes.json").read_text(encoding="utf-8"))["votes"]
    stars = {r["id"]: r["stars"] for r in read_manifest()}
    res = {
        "spec": "docs/specs/s41-baseline-comparison.md",
        "main": score(drawn, votes, stars),
        "without_the_three_named_products": score(drawn, votes, stars, skip=NAMED_BEFORE),
        # S42, report only (the decision is "main" alone): strict = all four judges say yes, and intervals
        "report_only": {
            "strict_4_of_4": score(drawn, votes, stars, min_agree=STRICT_AGREE),
            "intervals_main": bootstrap(drawn, votes, stars),
            "intervals_strict_4_of_4": bootstrap(drawn, votes, stars, min_agree=STRICT_AGREE),
        },
    }
    _write_once(a.out, res)
    print(json.dumps({k: v for k, v in res["main"].items() if k != "months"}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("draw")
    for name in ("--llm20", "--llm-items", "--texts", "--panel-dir", "--out"):
        p.add_argument(name, type=Path, required=True)
    p.set_defaults(run=run_draw)
    p = sub.add_parser("votes")
    p.add_argument("--judges", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=run_votes)
    p = sub.add_parser("score")
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=run_score)
    a = ap.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
