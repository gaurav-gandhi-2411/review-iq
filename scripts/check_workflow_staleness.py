"""Alert when a critical scheduled workflow has not succeeded on main for longer than its threshold.

Why this exists (S38): GitHub starts this repo's scheduled workflows 3.5 to 6.5 hours late
(measured 2026-12-18/19), and has been seen to skip runs. GG accepted the lateness; what must
not go unnoticed is a run that never happens. Each workflow's own failure alert (the
schedule-failure-alert action) fires only when the workflow RUNS and fails, so a skipped or
never-started run is invisible to it. This check looks from outside GitHub Actions.

For each critical workflow it reads the newest successful run on main from the PUBLIC GitHub
REST API, unauthenticated (no token anywhere), and compares its start time with the threshold.

Output: one JSON line per finding on stdout. Cloud Run parses these as structured logs, so
`severity` becomes the log severity and `event`/`workflow` become jsonPayload fields that the
log-based metrics key on:
  workflow_fresh            INFO   last success within the threshold
  workflow_stale            ERROR  last success older than the threshold, or none on main
  staleness_check_error     ERROR  could not verify (API error, bad response): fail closed
  staleness_rate_limited    WARNING the shared unauthenticated limit (60 requests/hour per
                            egress IP) is used up; nothing is concluded and no heartbeat is
                            logged, so a check that never completes trips the heartbeat
                            absence alert instead of paging on every throttled run
  staleness_check_complete  INFO   heartbeat: the check ran to the end (any stale or error
                            lines above it still alert on their own)

Exit: 0 all fresh; 1 any stale or error; 0 when rate limited (the heartbeat covers it).

Budget: one request per workflow (6 per run). Each response's X-RateLimit-Remaining is read
and the run stops before it would go below zero.

Drill: STALENESS_THRESHOLD_OVERRIDES="db-backup.yml=0.01" forces one workflow stale for one
execution (see ops/runbooks/workflow-staleness.md). Stdlib only.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

REPO = "gaurav-gandhi-2411/review-iq"
API = "https://api.github.com"
USER_AGENT = "review-iq-workflow-staleness-monitor"
TIMEOUT_S = 20
RETRIES = 3


@dataclass(frozen=True)
class Watched:
    file: str
    label: str
    threshold_hours: float


# Thresholds are GG's (S38). A daily job late by up to ~6.5h can show a gap of ~27h between
# successes, so 30h leaves room for the measured lateness while still catching one missed day.
# The weekly restore test gets 9 days: it was seen starting 12h late (2026-12-14), and 8 days left
# only ~24h over its 7-day gap.
WATCHED: tuple[Watched, ...] = (
    Watched("db-backup.yml", "db-backup", 30),
    Watched("db-restore-test.yml", "db-restore-test", 9 * 24),
    Watched("schema-drift-check.yml", "schema-drift", 30),
    Watched("migration-drift-check.yml", "migration-drift", 30),
    Watched("live-freshness.yml", "deploy-freshness", 30),
    Watched("alert-path-canary.yml", "alert-canary", 30),
)


class RateLimitedError(Exception):
    pass


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    remaining: int | None


Fetch = Callable[[str], Response]


def fetch_url(url: str) -> Response:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:  # noqa: S310 - fixed https host
            return Response(resp.status, resp.read(), _remaining(resp.headers))
    except urllib.error.HTTPError as exc:
        return Response(exc.code, exc.read(), _remaining(exc.headers))


def _remaining(headers: Mapping[str, str] | None) -> int | None:
    raw = headers.get("X-RateLimit-Remaining") if headers else None
    try:
        return int(raw) if raw is not None else None
    except ValueError:
        return None


def parse_overrides(raw: str) -> dict[str, float]:
    """`file=hours,file=hours` -> {file: hours}. Unknown files or bad numbers raise."""
    known = {w.file for w in WATCHED}
    out: dict[str, float] = {}
    for part in filter(None, (p.strip() for p in raw.split(","))):
        file, sep, hours = part.partition("=")
        if not sep or file not in known:
            raise ValueError(f"bad override {part!r}; expected <watched file>=<hours>")
        value = float(hours)
        if value <= 0:
            raise ValueError(f"override for {file} must be > 0 hours")
        out[file] = value
    return out


def get_with_retry(fetch: Fetch, url: str, sleep: Callable[[float], None]) -> Response:
    last: Response | None = None
    for attempt in range(RETRIES):
        try:
            resp = fetch(url)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = Response(0, str(exc).encode(), None)
        else:
            if resp.status in (403, 429) and resp.remaining == 0:
                raise RateLimitedError(url)
            if resp.status < 500:
                return resp
            last = resp
        sleep(2**attempt)
    assert last is not None
    return last


def last_success(
    fetch: Fetch, file: str, sleep: Callable[[float], None]
) -> tuple[dict | None, int | None]:
    url = f"{API}/repos/{REPO}/actions/workflows/{file}/runs?status=success&branch=main&per_page=1"
    resp = get_with_retry(fetch, url, sleep)
    if resp.status != 200:
        raise RuntimeError(f"GET {file} runs -> HTTP {resp.status}: {resp.body[:200]!r}")
    data = json.loads(resp.body)
    runs = data.get("workflow_runs")
    if not isinstance(runs, list) or not isinstance(data.get("total_count"), int):
        raise RuntimeError(f"GET {file} runs: unexpected response shape")
    return (runs[0] if runs else None), resp.remaining


def parse_ts(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def emit(severity: str, event: str, message: str, **fields: object) -> None:
    print(
        json.dumps({"severity": severity, "event": event, "message": message, **fields}), flush=True
    )


def run(
    fetch: Fetch = fetch_url,
    now: datetime | None = None,
    overrides: Mapping[str, float] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    now = now or datetime.now(UTC)
    overrides = overrides or {}
    remaining: int | None = None
    stale = errors = 0
    for index, w in enumerate(WATCHED):
        needed = len(WATCHED) - index
        if remaining is not None and remaining < needed:
            emit(
                "WARNING",
                "staleness_rate_limited",
                f"rate limit: {remaining} requests left, {needed} needed; check incomplete",
                remaining=remaining,
            )
            return 0
        threshold = overrides.get(w.file, w.threshold_hours)
        try:
            run_obj, remaining = last_success(fetch, w.file, sleep)
            if run_obj is None:
                stale += 1
                emit(
                    "ERROR",
                    "workflow_stale",
                    f"{w.label}: no successful run on main at all (threshold {threshold}h)",
                    workflow=w.label,
                    file=w.file,
                    threshold_hours=threshold,
                    last_success_at=None,
                    age_hours=None,
                )
                continue
            started = parse_ts(run_obj.get("run_started_at") or run_obj["created_at"])
            age = round((now - started).total_seconds() / 3600, 2)
            fields = {
                "workflow": w.label,
                "file": w.file,
                "threshold_hours": threshold,
                "last_success_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "age_hours": age,
                "run_url": run_obj.get("html_url"),
                "threshold_overridden": w.file in overrides,
            }
            if age > threshold:
                stale += 1
                emit(
                    "ERROR",
                    "workflow_stale",
                    f"{w.label}: last success on main {age}h ago, threshold {threshold}h",
                    **fields,
                )
            else:
                emit(
                    "INFO",
                    "workflow_fresh",
                    f"{w.label}: last success on main {age}h ago (threshold {threshold}h)",
                    **fields,
                )
        except RateLimitedError:
            emit(
                "WARNING",
                "staleness_rate_limited",
                f"rate limited while reading {w.file}; check incomplete",
                remaining=0,
            )
            return 0
        except (RuntimeError, ValueError, KeyError, json.JSONDecodeError) as exc:
            errors += 1
            emit(
                "ERROR",
                "staleness_check_error",
                f"{w.label}: could not verify: {exc}",
                workflow=w.label,
                file=w.file,
            )
    emit(
        "INFO",
        "staleness_check_complete",
        f"checked {len(WATCHED)} workflows: {stale} stale, {errors} unverifiable",
        stale=stale,
        errors=errors,
        rate_limit_remaining=remaining,
    )
    return 1 if stale or errors else 0


def main() -> int:
    try:
        overrides = parse_overrides(os.environ.get("STALENESS_THRESHOLD_OVERRIDES", ""))
        return run(overrides=overrides)
    except Exception as exc:  # fail closed and loud: an unexpected crash must still alert
        emit("ERROR", "staleness_check_error", f"checker crashed: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
