"""web/scripts/vercel-ignore.sh decides whether Vercel builds web/ (exit 1) or skips (exit 0).

Each test builds a throwaway git repo with a local bare `origin` and runs the real script, so the
exact scenarios that burned deployments / skipped real changes are proven, not described.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "web" / "scripts" / "vercel-ignore.sh"


def _find_bash() -> str | None:
    """A bash that can run a script given a native Windows path.

    On Windows, PATH order decides what `bash` means: from PowerShell it is often the WSL
    launcher in System32, which cannot run a `C:\\...` script path (exit 127) and made every
    test here fail while Linux CI passed. Prefer Git for Windows' bash, located relative to git
    itself, and never accept the System32 launcher.
    """
    if os.name == "nt":
        git_exe = shutil.which("git")
        if git_exe:
            root = Path(git_exe).resolve().parent.parent  # <Git>/cmd/git.exe -> <Git>
            for rel in ("bin/bash.exe", "usr/bin/bash.exe"):
                if (root / rel).is_file():
                    return str(root / rel)
        found = shutil.which("bash")
        if found and "system32" in found.lower():
            return None
        return found
    return shutil.which("bash")


BASH = _find_bash()
pytestmark = pytest.mark.skipif(BASH is None, reason="bash not available")

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def git(cwd: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
    )
    return out.stdout.strip()


def commit(repo: Path, rel: str, text: str) -> str:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", f"change {rel}")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(remote), str(work))
    git(work, "checkout", "-q", "-b", "main")
    commit(work, "web/src/App.tsx", "v1")
    commit(work, "README.md", "r1")
    git(work, "push", "-q", "origin", "main")
    (work / "web" / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(SCRIPT, work / "web" / "scripts" / "vercel-ignore.sh")
    git(work, "checkout", "-q", "-b", "feature")
    return work


def run(repo: Path, **env: str) -> int:
    clean = {k: v for k, v in os.environ.items() if not k.startswith("VERCEL_")}
    r = subprocess.run(
        [BASH or "bash", str(repo / "web" / "scripts" / "vercel-ignore.sh")],
        cwd=repo / "web",
        capture_output=True,
        text=True,
        env={**clean, **env},
        check=False,
    )
    return r.returncode


def test_docs_only_multi_commit_pr_is_skipped(repo: Path) -> None:
    commit(repo, "docs/a.md", "1")
    commit(repo, "docs/b.md", "2")
    commit(repo, "ops/c.md", "3")
    assert run(repo) == 0


def test_web_change_followed_by_docs_only_tip_still_builds(repo: Path) -> None:
    # The PR 263 shape: the old HEAD^..HEAD rule saw only the docs tip and skipped.
    commit(repo, "web/src/Dashboard.tsx", "new")
    commit(repo, "docs/notes.md", "tip is docs only")
    assert (
        subprocess.run(
            ["git", "diff", "--quiet", "HEAD^", "HEAD", "--", "web"], cwd=repo
        ).returncode
        == 0
    )
    assert run(repo) == 1


def test_previous_deployed_sha_lets_a_docs_push_after_a_built_web_change_skip(repo: Path) -> None:
    web_sha = commit(repo, "web/src/Dashboard.tsx", "new")
    commit(repo, "docs/notes.md", "docs after the deployed web commit")
    assert run(repo, VERCEL_GIT_PREVIOUS_SHA=web_sha) == 0


def test_web_change_after_previous_deploy_builds(repo: Path) -> None:
    prev = commit(repo, "docs/a.md", "1")
    commit(repo, "web/src/Other.tsx", "x")
    assert run(repo, VERCEL_GIT_PREVIOUS_SHA=prev) == 1


def test_merge_of_main_does_not_build_when_the_pr_itself_has_no_web_change(repo: Path) -> None:
    commit(repo, "docs/a.md", "pr docs")
    git(repo, "checkout", "-q", "main")
    commit(repo, "web/src/FromMain.tsx", "someone else's web change")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "feature")
    git(repo, "fetch", "-q", "origin")
    git(repo, "merge", "-q", "--no-edit", "origin/main")
    # HEAD^..HEAD of a merge commit includes FromMain.tsx (old rule: build); the PR has none.
    assert run(repo) == 0


def test_unknown_base_fails_open_and_builds(repo: Path) -> None:
    commit(repo, "docs/a.md", "1")
    git(repo, "remote", "remove", "origin")
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert run(repo, VERCEL_GIT_PREVIOUS_SHA="0" * 40) == 1


# --- Vercel's real clone shape (S18 Z4a): shallow, one branch, no origin/main, no previous sha ---


def vercel_clone(
    tmp_path: Path, *, depth: int, keep_origin: bool, feature_files: list[str]
) -> Path:
    """Remote with main (incl. a recent web/ change on main) + a feature branch, then the clone
    Vercel makes: `git clone --depth=N --branch feature`, which has no origin/main ref."""
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(remote), str(seed))
    git(seed, "checkout", "-q", "-b", "main")
    commit(seed, "web/src/App.tsx", "v1")
    commit(seed, "README.md", "r1")
    commit(seed, "web/src/MainRecent.tsx", "a web change that landed on main just before the PR")
    git(seed, "push", "-q", "origin", "main")
    git(seed, "checkout", "-q", "-b", "feature")
    for i, rel in enumerate(feature_files):
        commit(seed, rel, f"pr {i}")
    git(seed, "push", "-q", "origin", "feature")
    clone = tmp_path / "vercel"
    git(
        tmp_path,
        "clone",
        "-q",
        f"--depth={depth}",
        "--branch",
        "feature",
        remote.as_uri(),
        str(clone),
    )
    assert git(clone, "rev-parse", "--is-shallow-repository") == "true"
    assert git(clone, "branch", "-r", "--list", "origin/main") == ""
    (clone / "web" / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(SCRIPT, clone / "web" / "scripts" / "vercel-ignore.sh")
    if not keep_origin:
        git(clone, "remote", "remove", "origin")
    return clone


def test_shallow_clone_with_working_origin_fetches_base_and_skips_docs_only(
    tmp_path: Path,
) -> None:
    clone = vercel_clone(
        tmp_path, depth=2, keep_origin=True, feature_files=["docs/a.md", "docs/b.md"]
    )
    assert run(clone) == 0


def test_shallow_no_remote_docs_only_window_is_skipped(tmp_path: Path) -> None:
    # The PR 267 shape: nothing to fetch from, previous sha unset; the cloned commits are docs.
    clone = vercel_clone(
        tmp_path, depth=3, keep_origin=False, feature_files=["docs/a.md", "docs/b.md"]
    )
    assert run(clone) == 0


def test_shallow_no_remote_web_change_in_pr_builds(tmp_path: Path) -> None:
    clone = vercel_clone(
        tmp_path, depth=3, keep_origin=False, feature_files=["docs/a.md", "web/src/New.tsx"]
    )
    assert run(clone) == 1


def test_shallow_no_remote_web_change_on_main_inside_window_overbuilds_not_skips(
    tmp_path: Path,
) -> None:
    # Documented trade-off: the window cannot tell main web/ change from the PR web/ change.
    clone = vercel_clone(tmp_path, depth=3, keep_origin=False, feature_files=["docs/a.md"])
    assert run(clone) == 1


def test_shallow_public_url_base_is_exact_when_origin_is_missing(tmp_path: Path) -> None:
    clone = vercel_clone(tmp_path, depth=3, keep_origin=False, feature_files=["docs/a.md"])
    remote = tmp_path / "remote.git"
    assert run(clone, VERCEL_IGNORE_PUBLIC_URL=remote.as_uri()) == 0


def test_shallow_public_url_base_still_builds_a_real_web_change(tmp_path: Path) -> None:
    clone = vercel_clone(tmp_path, depth=3, keep_origin=False, feature_files=["web/src/New.tsx"])
    remote = tmp_path / "remote.git"
    assert run(clone, VERCEL_IGNORE_PUBLIC_URL=remote.as_uri()) == 1


def test_depth_one_clone_has_no_window_and_fails_open(tmp_path: Path) -> None:
    clone = vercel_clone(tmp_path, depth=1, keep_origin=False, feature_files=["docs/a.md"])
    assert run(clone) == 1


def test_production_deploy_never_skips_on_the_shallow_window_guess(tmp_path: Path) -> None:
    clone = vercel_clone(
        tmp_path, depth=3, keep_origin=False, feature_files=["docs/a.md", "docs/b.md"]
    )
    assert run(clone, VERCEL_ENV="production") == 1


# --- Production pushes to main (S37): merge-base(HEAD, main) is HEAD, so it is never a base ---


def main_push_clone(tmp_path: Path, *, web_since_deploy: bool, depth: int = 2) -> tuple[Path, str]:
    """The clone Vercel makes for a production deploy: shallow, of main itself. Returns the clone
    and the last deployed commit, which is older than the clone's window (as in production)."""
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "-q", str(remote), str(seed))
    git(seed, "checkout", "-q", "-b", "main")
    commit(seed, "web/src/App.tsx", "v1")
    deployed = commit(seed, "README.md", "the commit production was last built from")
    for i in range(depth + 1):
        commit(seed, f"docs/n{i}.md", "docs-only commits push the deployed one out of the window")
    if web_since_deploy:
        commit(seed, "web/src/App.tsx", "v2: the change that never shipped")
    commit(seed, "docs/tip.md", "tip")
    git(seed, "push", "-q", "origin", "main")
    clone = tmp_path / "vercel"
    git(
        tmp_path, "clone", "-q", f"--depth={depth}", "--branch", "main", remote.as_uri(), str(clone)
    )
    assert git(clone, "rev-parse", "--is-shallow-repository") == "true"
    missing = subprocess.run(["git", "cat-file", "-e", f"{deployed}^{{commit}}"], cwd=clone)
    assert missing.returncode != 0  # the deployed commit is outside the clone, as on Vercel
    (clone / "web" / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(SCRIPT, clone / "web" / "scripts" / "vercel-ignore.sh")
    return clone, deployed


def test_production_push_with_origin_main_and_no_previous_sha_builds(tmp_path: Path) -> None:
    # The S37 incident: base = merge-base with main = HEAD, "web/ unchanged", production skipped.
    clone, _ = main_push_clone(tmp_path, web_since_deploy=True)
    assert git(clone, "rev-parse", "origin/main") == git(clone, "rev-parse", "HEAD")
    assert run(clone, VERCEL_ENV="production") == 1


def test_production_push_via_public_url_base_builds(tmp_path: Path) -> None:
    clone, _ = main_push_clone(tmp_path, web_since_deploy=True)
    git(clone, "remote", "remove", "origin")
    remote = tmp_path / "remote.git"
    assert run(clone, VERCEL_ENV="production", VERCEL_IGNORE_PUBLIC_URL=remote.as_uri()) == 1


def test_production_push_fetches_previous_sha_outside_window_and_builds_web_change(
    tmp_path: Path,
) -> None:
    clone, deployed = main_push_clone(tmp_path, web_since_deploy=True)
    assert run(clone, VERCEL_ENV="production", VERCEL_GIT_PREVIOUS_SHA=deployed) == 1


def test_production_push_fetches_previous_sha_and_skips_docs_only(tmp_path: Path) -> None:
    clone, deployed = main_push_clone(tmp_path, web_since_deploy=False)
    assert run(clone, VERCEL_ENV="production", VERCEL_GIT_PREVIOUS_SHA=deployed) == 0
