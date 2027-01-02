"""scripts/check_live_freshness.py: stale, fresh and fail-closed cases on a throwaway git repo."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_live_freshness as clf  # noqa: E402

DAY = 86400
T0 = 1_760_000_000  # fixed epoch: commit times are set explicitly, so results are deterministic


def _git(repo: Path, *args: str, when: int | None = None) -> str:
    env = None
    if when is not None:
        stamp = f"{when} +0000"
        env = {
            **os.environ,
            "GIT_AUTHOR_DATE": stamp,
            "GIT_COMMITTER_DATE": stamp,
        }
    out = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True, env=env
    )
    return out.stdout.strip()


def _commit(repo: Path, path: str, when: int) -> str:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"{path} {when}\n", encoding="utf-8")
    _git(repo, "add", path)
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", path, when=when)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def _check(repo: Path, sha: str, paths: list[str], now: int) -> clf.Result:
    return clf.check_surface(
        "web", sha, paths, repo=repo, main_ref="main", max_lag_hours=24, now=now
    )


def test_live_at_last_change_is_ok_even_if_main_moved_on_elsewhere(repo: Path) -> None:
    live = _commit(repo, "web/a.ts", T0)
    _commit(repo, "app/x.py", T0 + DAY)  # not a web path: does not make web stale
    r = _check(repo, live, ["web/**"], now=T0 + 30 * DAY)
    assert r.ok, r.detail


def test_undeployed_change_older_than_24h_is_stale(repo: Path) -> None:
    live = _commit(repo, "web/a.ts", T0)
    first = _commit(repo, "web/b.ts", T0 + DAY)
    _commit(repo, "web/c.ts", T0 + 2 * DAY)
    r = _check(repo, live, ["web/**"], now=T0 + 3 * DAY)
    assert not r.ok
    assert "STALE" in r.detail and "2 main commit(s)" in r.detail
    assert first[:12] in r.detail and "48.0h" in r.detail  # lag runs from the OLDEST one


def test_undeployed_change_inside_24h_is_within_grace(repo: Path) -> None:
    live = _commit(repo, "web/a.ts", T0)
    _commit(repo, "web/b.ts", T0 + DAY)
    r = _check(repo, live, ["web/**"], now=T0 + DAY + 23 * 3600)
    assert r.ok and "within grace" in r.detail


@pytest.mark.parametrize("bad", ["unknown", "", "60117920", "z" * 40])
def test_unknown_or_malformed_sha_fails(repo: Path, bad: str) -> None:
    _commit(repo, "web/a.ts", T0)
    r = _check(repo, bad, ["web/**"], now=T0)
    assert not r.ok and "UNKNOWN" in r.detail


def test_sha_missing_from_repo_fails(repo: Path) -> None:
    _commit(repo, "web/a.ts", T0)
    r = _check(repo, "a" * 40, ["web/**"], now=T0)
    assert not r.ok and "not a commit" in r.detail


def test_sha_not_on_main_fails(repo: Path) -> None:
    _commit(repo, "web/a.ts", T0)
    _git(repo, "switch", "-q", "-c", "side")
    side = _commit(repo, "web/side.ts", T0 + 1)
    _git(repo, "switch", "-q", "main")
    r = _check(repo, side, ["web/**"], now=T0 + 2)
    assert not r.ok and "not on main" in r.detail


def test_api_paths_come_from_the_deploy_workflow_filter() -> None:
    paths = clf.deploy_trigger_paths()
    assert "app/**" in paths and "Dockerfile" in paths and "uv.lock" in paths
    assert "web/**" not in paths


def test_missing_deploy_filter_fails_closed(tmp_path: Path) -> None:
    wf = tmp_path / "deploy.yml"
    wf.write_text("on:\n  push:\n    branches: [main]\njobs: {}\n", encoding="utf-8")
    with pytest.raises(clf.CheckError):
        clf.deploy_trigger_paths(wf)


def test_main_reports_failure_for_an_unknown_live_sha(capsys: pytest.CaptureFixture[str]) -> None:
    head = _git(ROOT, "rev-parse", "HEAD")
    code = clf.main(
        ["--main-ref", "HEAD", "--live-sha", "web=unknown", "--live-sha", f"api={head}"]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "[FAIL] web" in out and "[ok] api" in out and "FRESHNESS OVERALL: FAIL (web)" in out
