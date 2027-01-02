"""Fail when the live web app or API lags main's last change to its own paths by more than 24h.

Why this exists (S38): production web sat on the 2026-10-09 build for 69 days. Every push to main
after it was skipped by Vercel's ignore step, each skip looked like a normal "Canceled" deployment,
and the uptime checks stayed green because the old build still answered 200. Nothing compared what
is live with what is merged. This script does, for both surfaces:

  web  live SHA from https://app.samidhareviews.xyz/version.json (web/scripts/write-version.mjs);
       its paths are web/ (what web/scripts/vercel-ignore.sh builds on).
  api  live SHA from https://api.samidhareviews.xyz/version (app/api/ops.py); its paths are read
       from the push.paths filter of .github/workflows/deploy-cloud-run.yml, so a change that
       cannot trigger a deploy never counts as undeployed.

Per surface: the main commits (first-parent) after the live SHA that touch its paths are
"undeployed". None -> OK. Otherwise the oldest one's commit time sets the lag; over the limit -> STALE.

Fails closed (rule 98a): an unreachable endpoint, a body that is not JSON, a SHA that is not 40-hex
(including "unknown"), a SHA this clone does not have, a SHA not on main, or an unreadable deploy
path filter are each a failure, never a skip. Needs a full-history clone (fetch-depth: 0).

Usage:
    python scripts/check_live_freshness.py [--max-lag-hours 24] [--main-ref origin/main]
        [--live-sha web=<sha>] [--live-sha api=<sha>]   # override the fetch, for proofs/tests
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPLOY_WORKFLOW = ROOT / ".github" / "workflows" / "deploy-cloud-run.yml"
WEB_URL = "https://app.samidhareviews.xyz/version.json"
API_URL = "https://api.samidhareviews.xyz/version"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
USER_AGENT = "review-iq-freshness-check"


class CheckError(Exception):
    """A fail-closed condition: the surface cannot be shown to be fresh."""


@dataclass(frozen=True)
class Result:
    surface: str
    ok: bool
    detail: str


def deploy_trigger_paths(workflow: Path = DEPLOY_WORKFLOW) -> list[str]:
    """The `on.push.paths` list of the deploy workflow, by a structural text scan.

    PyYAML is not a declared dependency (see scripts/check_scheduled_workflows_alert.py), and the
    block shape here is fixed: `push:` then an indented `paths:` then `- "glob"` items.
    """
    lines = workflow.read_text(encoding="utf-8").splitlines()
    paths: list[str] = []
    in_push = in_paths = False
    paths_indent = -1
    for line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        if not stripped or stripped.startswith("#"):
            continue
        if in_paths:
            if stripped.startswith("- ") and indent > paths_indent:
                paths.append(stripped[2:].strip().strip("'\""))
                continue
            break
        if stripped == "push:":
            in_push = True
        elif in_push and stripped == "paths:":
            in_paths, paths_indent = True, indent
    if not paths:
        raise CheckError(f"no push.paths filter found in {workflow.name}")
    return paths


def fetch_live_sha(url: str, attempts: int = 3) -> str:
    last = ""
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 (fixed https URLs)
                body = resp.read(65536).decode("utf-8", errors="replace")
            try:
                sha = json.loads(body).get("sha", "")
            except (ValueError, AttributeError):
                raise CheckError(f"{url} did not return a JSON object with a sha") from None
            return str(sha)
        except CheckError:
            raise
        except urllib.error.HTTPError as exc:
            if exc.code < 500:
                raise CheckError(f"{url} returned HTTP {exc.code}") from None
            last = f"HTTP {exc.code}"
            time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = f"{type(exc).__name__}: {exc}"
            time.sleep(2 * (attempt + 1))
    raise CheckError(f"{url} unreachable after {attempts} attempts ({last})")


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 (fixed git argv, no shell)
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def check_surface(
    surface: str,
    live_sha: str,
    pathspecs: list[str],
    *,
    repo: Path,
    main_ref: str,
    max_lag_hours: float,
    now: float,
) -> Result:
    sha = live_sha.strip().lower()
    if not SHA_RE.match(sha):
        return Result(surface, False, f"live sha is {live_sha!r}, not a 40-hex commit (UNKNOWN)")
    if _git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        return Result(surface, False, f"live sha {sha[:12]} is not a commit in this repo")
    if _git(repo, "merge-base", "--is-ancestor", sha, main_ref).returncode != 0:
        return Result(surface, False, f"live sha {sha[:12]} is not on {main_ref}")
    log = _git(
        repo,
        "log",
        "--first-parent",
        "--reverse",
        "--format=%H %ct",
        f"{sha}..{main_ref}",
        "--",
        *[f":(glob){p}" for p in pathspecs],
    )
    if log.returncode != 0:
        return Result(surface, False, f"git log failed: {log.stderr.strip()}")
    pending = [line.split() for line in log.stdout.splitlines() if line.strip()]
    if not pending:
        return Result(surface, True, f"live {sha[:12]} includes every change to its paths")
    oldest_sha, oldest_ts = pending[0][0], int(pending[0][1])
    lag_h = (now - oldest_ts) / 3600
    detail = (
        f"live {sha[:12]}; {len(pending)} main commit(s) to its paths not live, oldest "
        f"{oldest_sha[:12]} landed {lag_h:.1f}h ago (limit {max_lag_hours:g}h)"
    )
    if lag_h > max_lag_hours:
        return Result(surface, False, f"STALE: {detail}")
    return Result(surface, True, f"within grace: {detail}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--max-lag-hours", type=float, default=24.0)
    parser.add_argument("--main-ref", default="origin/main")
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument(
        "--live-sha",
        action="append",
        default=[],
        metavar="SURFACE=SHA",
        help="use this SHA instead of fetching the live one (web or api)",
    )
    args = parser.parse_args(argv)

    overrides: dict[str, str] = {}
    for item in args.live_sha:
        name, _, value = item.partition("=")
        if name not in ("web", "api") or not value:
            parser.error(f"--live-sha expects web=<sha> or api=<sha>, got {item!r}")
        overrides[name] = value

    now = time.time()
    results: list[Result] = []
    for surface, url in (("web", WEB_URL), ("api", API_URL)):
        try:
            paths = ["web/**"] if surface == "web" else deploy_trigger_paths()
            live = overrides.get(surface) or fetch_live_sha(url)
            results.append(
                check_surface(
                    surface,
                    live,
                    paths,
                    repo=args.repo,
                    main_ref=args.main_ref,
                    max_lag_hours=args.max_lag_hours,
                    now=now,
                )
            )
        except CheckError as exc:
            results.append(Result(surface, False, str(exc)))

    for r in results:
        print(f"[{'ok' if r.ok else 'FAIL'}] {r.surface}: {r.detail}")
    failed = [r.surface for r in results if not r.ok]
    print("FRESHNESS OVERALL: " + ("ok" if not failed else f"FAIL ({', '.join(failed)})"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
