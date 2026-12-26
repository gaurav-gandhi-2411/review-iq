"""Every workflow that needs Postgres survives one registry refusing the image.

On 2026-12-24 ECR Public answered "Data limit exceeded" and the nightly backup did not run. These
tests execute the real shell (extracted from the YAML) against a fake `docker`: the pull step of the
backup and restore-test workflows, and the start-postgres action used by the schema drift,
pre-cutover and bypassrls workflows.

SURFACE: the retry, fallback and readiness logic only. They do not prove either registry is up.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
ACTION = WORKFLOWS.parent / "actions" / "start-postgres" / "action.yml"
LOCAL_TAG = "review-iq-postgres:17"
STEPS = [
    ("db-backup.yml", "Pull postgres:17 image (pg_dump 17)"),
    ("db-restore-test.yml", "Pull postgres:17 image"),
]

# Logs every call; `docker pull` fails when the image matches $REFUSE.
_FAKE_DOCKER = """#!/usr/bin/env bash
echo "$*" >> "$DOCKER_LOG"
if [ "$1" = pull ] && [[ "$2" =~ $REFUSE ]]; then
  echo "Error response from daemon: error from registry: Data limit exceeded" >&2
  exit 1
fi
if [ "$1" = exec ]; then exit "$NOT_READY"; fi
"""


def _step_script(workflow: str, step_name: str) -> str:
    wf = yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))
    for job in wf["jobs"].values():
        for step in job["steps"]:
            if step.get("name") == step_name:
                return str(step["run"])
    raise AssertionError(f"{workflow} has no {step_name!r} step")


def _run(tmp_path: Path, script: str, refuse: str, not_ready: int = 0) -> tuple[int, list[str]]:
    bash = shutil.which("bash")
    assert bash, "bash is required to execute the workflow step"
    fake = tmp_path / "docker"
    fake.write_text(_FAKE_DOCKER, encoding="utf-8", newline="\n")
    fake.chmod(0o755)
    step = tmp_path / "step.sh"
    step.write_text(script, encoding="utf-8", newline="\n")
    log = tmp_path / "docker.log"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "DOCKER_LOG": log.as_posix(),
        "REFUSE": refuse,
        "PULL_RETRY_SECONDS": "0",
        "PG_RETRY_SECONDS": "0",
        "PG_POLL_SECONDS": "0",
        "PG_POLL_TRIES": "3",
        "PG_VERSION": "17",
        "NOT_READY": str(not_ready),
    }
    result = subprocess.run(  # noqa: S603 -- executes this repo's own workflow step
        [bash, "-e", step.as_posix()], env=env, capture_output=True, text=True, check=False
    )
    return result.returncode, log.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize(("workflow", "step"), STEPS)
@pytest.mark.parametrize(
    ("refuse", "code", "pulls"),
    [
        ("^none$", 0, 1),  # first registry works: one pull
        ("ecr", 0, 2),  # the 2026-12-24 failure: the second registry is used
        (".", 1, 4),  # both down: two rounds, then a real failure (the alert must still fire)
    ],
)
def test_pull_falls_back_then_fails_loudly(
    tmp_path: Path, workflow: str, step: str, refuse: str, code: int, pulls: int
) -> None:
    returncode, calls = _run(tmp_path, _step_script(workflow, step), refuse)
    assert returncode == code
    assert sum(c.startswith("pull ") for c in calls) == pulls
    assert any(c.startswith("tag ") and c.endswith(LOCAL_TAG) for c in calls) is (code == 0)


@pytest.mark.parametrize(("workflow", "step"), STEPS)
def test_later_steps_use_the_local_tag(workflow: str, step: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    pull = _step_script(workflow, step)
    assert text.count("public.ecr.aws") == pull.count("public.ecr.aws") == 1
    assert text.count(LOCAL_TAG) >= 2


def _action_script() -> str:
    steps = yaml.safe_load(ACTION.read_text(encoding="utf-8"))["runs"]["steps"]
    assert len(steps) == 1
    return str(steps[0]["run"])


@pytest.mark.parametrize(
    ("refuse", "code", "pulls"), [("^none$", 0, 1), ("ecr", 0, 2), (".", 1, 4)]
)
def test_start_postgres_falls_back_then_fails_loudly(
    tmp_path: Path, refuse: str, code: int, pulls: int
) -> None:
    returncode, calls = _run(tmp_path, _action_script(), refuse)
    assert returncode == code
    assert sum(c.startswith("pull ") for c in calls) == pulls
    assert any(c.startswith("run ") for c in calls) is (code == 0)


def test_start_postgres_fails_when_the_server_never_becomes_ready(tmp_path: Path) -> None:
    returncode, calls = _run(tmp_path, _action_script(), "^none$", not_ready=2)
    assert returncode == 1
    assert sum(c.startswith("exec ") for c in calls) == 3


def test_no_workflow_uses_a_postgres_service_container() -> None:
    """GitHub pulls `services:` images before any step, so they can never fall back."""
    offenders = [
        f"{path.name}:{job_id}"
        for path in sorted(WORKFLOWS.glob("*.yml"))
        for job_id, job in yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"].items()
        for service in (job.get("services") or {}).values()
        if "postgres" in str(service.get("image", ""))
    ]
    assert offenders == []
