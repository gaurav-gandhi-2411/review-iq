from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from scripts import reconcile_alert_issues as rai

REPO = "o/r"


def make_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    for name, text in files.items():
        (wf / name).write_text(text, encoding="utf-8")
    return tmp_path


class FakeGh:
    """Stands in for the gh CLI: open issues, run id -> workflow path, and a call log."""

    def __init__(self, issues: list[dict[str, object]], runs: dict[str, str]) -> None:
        self.issues = issues
        self.runs = runs
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str]) -> str:
        args = list(args)
        self.calls.append(args)
        if args[:2] == ["issue", "list"]:
            return json.dumps(self.issues)
        if args[0] == "api":
            run_id = args[1].rsplit("/", 1)[1]
            if run_id not in self.runs:
                raise rai.ReconcileError(f"run {run_id}: HTTP 404")
            return self.runs[run_id] + "\n"
        if args[:2] in (["issue", "comment"], ["issue", "close"]):
            return ""
        raise AssertionError(f"unexpected gh call {args}")

    def closed(self) -> list[str]:
        return [c[2] for c in self.calls if c[:2] == ["issue", "close"]]


def issue(number: int, title: str, run_id: str | None) -> dict[str, object]:
    link = f"[run](https://github.com/o/r/actions/runs/{run_id})" if run_id else "no link"
    return {"number": number, "title": title, "body": f"## {title}\n\n{link}"}


LIVE = {
    "live.yml": 'name: x\non:\n  schedule: []\nenv:\n  ALERT_TITLE: "Live check failing"\njobs: {}\n'
}


def test_orphan_is_closed_when_workflow_and_title_are_gone(tmp_path: Path) -> None:
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh(
        [issue(457, "Failover probe is failing", "1")],
        {"1": ".github/workflows/failover-probe.yml"},
    )
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 0
    assert gh.closed() == ["457"]
    comment = next(c for c in gh.calls if c[:2] == ["issue", "comment"])
    assert "failover-probe.yml is gone" in comment[comment.index("--body") + 1]


def test_issue_kept_while_its_workflow_exists(tmp_path: Path) -> None:
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh([issue(1, "Live check failing", "9")], {"9": ".github/workflows/live.yml"})
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 0
    assert gh.closed() == []


def test_issue_kept_when_another_workflow_carries_the_title(tmp_path: Path) -> None:
    # A check that moved to a new file keeps its title, so it can still close its own issue.
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh([issue(2, "Live check failing", "5")], {"5": ".github/workflows/old-name.yml"})
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 0
    assert gh.closed() == []


def test_title_quoted_only_in_a_comment_does_not_keep_an_orphan(tmp_path: Path) -> None:
    # Regression (S38 live run): the reconciler's own header comment quoted #457's title.
    files = {**LIVE, "reconcile.yml": '# #457 "Failover probe is failing" stayed open\nname: r\n'}
    root = make_repo(tmp_path, files)
    gh = FakeGh(
        [issue(457, "Failover probe is failing", "1")],
        {"1": ".github/workflows/failover-probe.yml"},
    )
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 0
    assert gh.closed() == ["457"]


def test_ref_suffix_on_run_path_is_ignored(tmp_path: Path) -> None:
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh([issue(3, "Whatever", "7")], {"7": ".github/workflows/live.yml@refs/heads/main"})
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 0
    assert gh.closed() == []


@pytest.mark.parametrize(
    ("run_id", "runs"),
    [
        (None, {}),  # no run link in the body
        ("4", {}),  # the run cannot be fetched
        ("4", {"4": ""}),  # the run has no workflow path
    ],
)
def test_unresolvable_issue_stays_open_and_fails(
    tmp_path: Path, run_id: str | None, runs: dict[str, str]
) -> None:
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh([issue(4, "Mystery alert", run_id)], runs)
    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=gh) == 1
    assert gh.closed() == []


def test_dry_run_closes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path, LIVE)
    gh = FakeGh([issue(457, "Failover probe is failing", "1")], {"1": ".github/workflows/gone.yml"})
    assert rai.main(["--repo", REPO, "--repo-root", str(root), "--dry-run"], gh=gh) == 0
    assert gh.closed() == []
    assert "[close] #457" in capsys.readouterr().out


def test_missing_workflow_dir_fails_closed(tmp_path: Path) -> None:
    gh = FakeGh([], {})
    assert rai.main(["--repo", REPO, "--repo-root", str(tmp_path)], gh=gh) == 1


def test_issue_list_error_fails_closed(tmp_path: Path) -> None:
    root = make_repo(tmp_path, LIVE)

    def broken(args: Sequence[str]) -> str:
        raise rai.ReconcileError("gh issue list failed: HTTP 502")

    assert rai.main(["--repo", REPO, "--repo-root", str(root)], gh=broken) == 1
