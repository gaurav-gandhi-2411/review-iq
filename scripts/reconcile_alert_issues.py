"""Close ci-alert issues that no workflow on main can ever update or close again.

Why this exists (S38): issue #457 "Failover probe is failing" stayed open from 2026-10-11 to
2026-12-19, while the failover probe passed every night. The issue was opened by
.github/workflows/failover-probe.yml through the schedule-failure-alert action, which closes its
issue only when the *same workflow* later succeeds. #504 deleted that workflow on 2026-10-12 (the
probe moved to a Cloud Run Job, which alerts through Cloud Monitoring), so nothing could ever
comment on or close the issue again. The open issue then reported a failure that was no longer
true, and was indistinguishable from a live alert.

An open issue labelled `ci-alert` is ORPHANED when both hold:
  1. the workflow file of the run linked in its body ("actions/runs/<id>") no longer exists on
     main, and
  2. no workflow file on main contains the issue's exact title (the action deduplicates by
     title, so a workflow that still carries the title can still update and close it -- e.g.
     a probe that moved to a new file keeps its issue).
An orphaned issue is closed with a comment naming the missing workflow. Every other open alert
issue is left alone, including the alert-path canary (#190), whose workflow carries its title.

Fail closed: if an issue's run cannot be resolved (no run link, API error, deleted run) the issue
is left OPEN and the script exits 1, so the scheduled run raises its own alert rather than
guessing. `--dry-run` reports without commenting or closing.

Uses the `gh` CLI (present on GitHub runners; GH_TOKEN from the workflow). Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

RUN_LINK = re.compile(r"/actions/runs/(\d+)")
WORKFLOW_DIR = Path(".github/workflows")

GhRunner = Callable[[Sequence[str]], str]


class ReconcileError(Exception):
    """An issue whose source could not be verified; it is left open."""


@dataclass(frozen=True)
class Verdict:
    number: int
    title: str
    action: str  # "keep", "close" or "unresolved"
    detail: str


def run_gh(args: Sequence[str]) -> str:
    result = subprocess.run(  # noqa: S603 - fixed program, arguments built from API data
        ["gh", *args], capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise ReconcileError(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()[:200]}")
    return result.stdout


def open_alert_issues(gh: GhRunner, repo: str, label: str) -> list[dict[str, object]]:
    out = gh(
        [
            "issue",
            "list",
            "--repo",
            repo,
            "--state",
            "open",
            "--label",
            label,
            "--limit",
            "200",
            "--json",
            "number,title,body",
        ]
    )
    issues = json.loads(out)
    if not isinstance(issues, list):
        raise ReconcileError("issue list did not return a JSON array")
    return issues


def strip_comment_lines(text: str) -> str:
    """Drop full-line YAML comments, so a title quoted in a comment (an incident note) does not
    count as a workflow carrying that title. Found live (S38): this job's own header comment
    quoted #457's title, and the first live run kept #457 open as a result. A title inside a
    trailing `# ...` comment on a code line still counts (fails toward keeping an issue open)."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def workflow_texts(repo_root: Path) -> dict[str, str]:
    wf_dir = repo_root / WORKFLOW_DIR
    texts = {
        f"{WORKFLOW_DIR.as_posix()}/{p.name}": strip_comment_lines(p.read_text(encoding="utf-8"))
        for p in sorted(wf_dir.iterdir())
        if p.suffix in {".yml", ".yaml"}
    }
    if not texts:
        raise ReconcileError(f"no workflow files under {wf_dir} (wrong --repo-root?)")
    return texts


def run_workflow_path(gh: GhRunner, repo: str, run_id: str) -> str:
    path = gh(["api", f"repos/{repo}/actions/runs/{run_id}", "--jq", ".path"]).strip()
    # A run's path may carry a ref suffix ("x.yml@refs/heads/main").
    path = path.split("@", 1)[0]
    if not path.startswith(f"{WORKFLOW_DIR.as_posix()}/"):
        raise ReconcileError(f"run {run_id} has no workflow path (got {path!r})")
    return path


def classify(
    issue: dict[str, object], gh: GhRunner, repo: str, workflows: dict[str, str]
) -> Verdict:
    number = int(str(issue["number"]))
    title = str(issue["title"])
    match = RUN_LINK.search(str(issue.get("body") or ""))
    if match is None:
        return Verdict(number, title, "unresolved", "no workflow run link in the issue body")
    try:
        source = run_workflow_path(gh, repo, match.group(1))
    except ReconcileError as exc:
        return Verdict(number, title, "unresolved", str(exc))
    if source in workflows:
        return Verdict(number, title, "keep", f"source {source} exists on main")
    carriers = sorted(name for name, text in workflows.items() if title in text)
    if carriers:
        return Verdict(
            number,
            title,
            "keep",
            f"source {source} is gone but {', '.join(carriers)} carries the title",
        )
    return Verdict(
        number, title, "close", f"source {source} is gone and no workflow on main carries the title"
    )


def close_comment(verdict: Verdict) -> str:
    return (
        f"**Closed as orphaned** by `scripts/reconcile_alert_issues.py`: {verdict.detail}.\n\n"
        "Nothing can update or close this issue again, so it no longer reports a live state. "
        "If the check it tracked still matters, its replacement alerts elsewhere."
    )


def main(argv: Sequence[str] | None = None, gh: GhRunner = run_gh) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--repo-root", type=Path, default=Path())
    parser.add_argument("--label", default="ci-alert")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    try:
        workflows = workflow_texts(args.repo_root)
        issues = open_alert_issues(gh, args.repo, args.label)
    except (ReconcileError, OSError, json.JSONDecodeError) as exc:
        print(f"[FAIL] {exc}")
        print("RECONCILE OVERALL: FAIL")
        return 1

    unresolved = 0
    for issue in issues:
        verdict = classify(issue, gh, args.repo, workflows)
        tag = {"keep": "keep", "close": "close", "unresolved": "FAIL"}[verdict.action]
        print(f"[{tag}] #{verdict.number} {verdict.title!r}: {verdict.detail}")
        if verdict.action == "unresolved":
            unresolved += 1
        elif verdict.action == "close" and not args.dry_run:
            num = str(verdict.number)
            gh(["issue", "comment", num, "--repo", args.repo, "--body", close_comment(verdict)])
            gh(["issue", "close", num, "--repo", args.repo, "--reason", "not planned"])
            print(f"        closed #{verdict.number}")

    status = "FAIL" if unresolved else "ok"
    print(
        f"RECONCILE OVERALL: {status} ({len(issues)} open alert issue(s), {unresolved} unresolved)"
    )
    return 1 if unresolved else 0


if __name__ == "__main__":
    sys.exit(main())
