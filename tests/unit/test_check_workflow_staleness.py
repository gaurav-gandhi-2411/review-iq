from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from scripts import check_workflow_staleness as cws

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def runs_body(started: str | None) -> bytes:
    if started is None:
        return json.dumps({"total_count": 0, "workflow_runs": []}).encode()
    run = {"run_started_at": started, "created_at": started, "html_url": "https://x/runs/1"}
    return json.dumps({"total_count": 1, "workflow_runs": [run]}).encode()


class FakeFetch:
    def __init__(self, by_file: dict[str, cws.Response], default: cws.Response) -> None:
        self.by_file = by_file
        self.default = default
        self.urls: list[str] = []

    def __call__(self, url: str) -> cws.Response:
        self.urls.append(url)
        for file, resp in self.by_file.items():
            if f"/workflows/{file}/" in url:
                return resp
        return self.default


FRESH = cws.Response(200, runs_body("2026-12-19T06:00:00Z"), 50)  # 6h old


def lines(capsys: pytest.CaptureFixture[str]) -> list[dict]:
    return [json.loads(x) for x in capsys.readouterr().out.splitlines()]


def no_sleep(_: float) -> None:
    return None


def test_all_fresh_exits_zero_with_heartbeat(capsys: pytest.CaptureFixture[str]) -> None:
    fetch = FakeFetch({}, FRESH)
    assert cws.run(fetch, NOW, sleep=no_sleep) == 0
    out = lines(capsys)
    assert [o["event"] for o in out[:-1]] == ["workflow_fresh"] * len(cws.WATCHED)
    assert out[-1]["event"] == "staleness_check_complete"
    assert out[-1]["stale"] == 0
    # unauthenticated, main only, successes only, one request per workflow
    assert len(fetch.urls) == len(cws.WATCHED)
    assert all("status=success&branch=main&per_page=1" in u for u in fetch.urls)


def test_old_success_is_stale_error(capsys: pytest.CaptureFixture[str]) -> None:
    old = cws.Response(200, runs_body("2026-12-18T05:00:00Z"), 50)  # 31h old
    assert cws.run(FakeFetch({"db-backup.yml": old}, FRESH), NOW, sleep=no_sleep) == 1
    out = lines(capsys)
    stale = [o for o in out if o["event"] == "workflow_stale"]
    assert len(stale) == 1
    assert stale[0]["severity"] == "ERROR"
    assert stale[0]["workflow"] == "db-backup"
    assert stale[0]["age_hours"] == 31.0
    assert out[-1]["event"] == "staleness_check_complete"


def test_boundary_exactly_at_threshold_is_fresh(capsys: pytest.CaptureFixture[str]) -> None:
    at = cws.Response(200, runs_body("2026-12-18T06:00:00Z"), 50)  # exactly 30h
    assert cws.run(FakeFetch({"db-backup.yml": at}, FRESH), NOW, sleep=no_sleep) == 0


def test_restore_test_uses_nine_day_threshold(capsys: pytest.CaptureFixture[str]) -> None:
    late = cws.Response(200, runs_body("2026-12-11T00:00:00Z"), 50)  # 8.5 days: fresh
    assert cws.run(FakeFetch({"db-restore-test.yml": late}, FRESH), NOW, sleep=no_sleep) == 0
    over = cws.Response(200, runs_body("2026-12-10T11:00:00Z"), 50)  # 9 days + 1h: stale
    assert cws.run(FakeFetch({"db-restore-test.yml": over}, FRESH), NOW, sleep=no_sleep) == 1


def test_never_succeeded_is_stale(capsys: pytest.CaptureFixture[str]) -> None:
    none = cws.Response(200, runs_body(None), 50)
    assert cws.run(FakeFetch({"live-freshness.yml": none}, FRESH), NOW, sleep=no_sleep) == 1
    stale = [o for o in lines(capsys) if o["event"] == "workflow_stale"]
    assert [s["workflow"] for s in stale] == ["deploy-freshness"]


def test_override_forces_stale(capsys: pytest.CaptureFixture[str]) -> None:
    overrides = cws.parse_overrides("db-backup.yml=0.01")
    assert cws.run(FakeFetch({}, FRESH), NOW, overrides, sleep=no_sleep) == 1
    stale = [o for o in lines(capsys) if o["event"] == "workflow_stale"]
    assert stale[0]["workflow"] == "db-backup"
    assert stale[0]["threshold_overridden"] is True


@pytest.mark.parametrize(
    "raw", ["nope.yml=1", "db-backup.yml", "db-backup.yml=0", "db-backup.yml=x"]
)
def test_bad_override_rejected(raw: str) -> None:
    with pytest.raises(ValueError):
        cws.parse_overrides(raw)


def test_rate_limited_response_stops_without_heartbeat(capsys: pytest.CaptureFixture[str]) -> None:
    limited = cws.Response(403, b'{"message":"API rate limit exceeded"}', 0)
    assert cws.run(FakeFetch({}, limited), NOW, sleep=no_sleep) == 0
    out = lines(capsys)
    assert [o["event"] for o in out] == ["staleness_rate_limited"]


def test_low_remaining_budget_stops_before_overrun(capsys: pytest.CaptureFixture[str]) -> None:
    low = cws.Response(200, runs_body("2026-12-19T06:00:00Z"), 2)
    fetch = FakeFetch({}, low)
    assert cws.run(fetch, NOW, sleep=no_sleep) == 0
    assert len(fetch.urls) == 1  # 2 left after the first call, 5 still needed -> stop
    out = lines(capsys)
    assert out[-1]["event"] == "staleness_rate_limited"
    assert all(o["event"] != "staleness_check_complete" for o in out)


@pytest.mark.parametrize(
    "resp",
    [
        cws.Response(404, b'{"message":"Not Found"}', 50),
        cws.Response(200, b"not json", 50),
        cws.Response(200, b'{"unexpected": true}', 50),
        cws.Response(502, b"bad gateway", 50),
    ],
)
def test_unverifiable_fails_closed(resp: cws.Response, capsys: pytest.CaptureFixture[str]) -> None:
    assert cws.run(FakeFetch({"db-backup.yml": resp}, FRESH), NOW, sleep=no_sleep) == 1
    errs = [o for o in lines(capsys) if o["event"] == "staleness_check_error"]
    assert len(errs) == 1
    assert errs[0]["severity"] == "ERROR"
    assert errs[0]["workflow"] == "db-backup"


def test_transient_5xx_is_retried(capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[str] = []

    def flaky(url: str) -> cws.Response:
        calls.append(url)
        return cws.Response(502, b"", 50) if len(calls) == 1 else FRESH

    assert cws.run(flaky, NOW, sleep=no_sleep) == 0
    assert len(calls) == len(cws.WATCHED) + 1


def test_main_crash_is_reported_as_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("STALENESS_THRESHOLD_OVERRIDES", "garbage")
    assert cws.main() == 1
    out = lines(capsys)
    assert out[0]["event"] == "staleness_check_error"
    assert out[0]["severity"] == "ERROR"
