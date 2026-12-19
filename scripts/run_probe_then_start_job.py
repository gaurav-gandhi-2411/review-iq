"""Entrypoint of the nightly `failover-probe` Cloud Run job: run the failover probe, then start the
`workflow-staleness` job. The two checks are independent.

Why (S38, GG decision): the staleness check needs a daily trigger, and a new Cloud Scheduler job
is not free (3 per billing account; this project already has 4). The existing nightly
`failover-probe-nightly` trigger starts this job, and this job starts the staleness job.

Independence:
- The probe runs first. Its exit code is this container's exit code, so "Failover probe failing"
  still means exactly that.
- The staleness job is ALWAYS started afterwards, whether the probe passed, failed or crashed. It
  runs as its own execution, with its own logs, metrics and exit code.
- If starting it fails, that is logged at WARNING (not ERROR, which would trip the failover alert)
  and the probe's exit code is kept. A staleness check that never runs trips its own heartbeat
  alert (no `staleness_check_complete` for 30h).

The probe source comes base64 in PROBE_SRC_B64 (inline mode of ops/probes/apply-failover-probe.sh),
or from /app/scripts/probe_failover.py when that env var is absent. The job is started with the
job's own service account token from the metadata server, which holds run.invoker on that one job
only. Stdlib only.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import traceback
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

PROBE_PATH = "/app/scripts/probe_failover.py"
TOKEN_URL = (
    "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
)
TIMEOUT_S = 20

Post = Callable[[str, dict[str, str]], tuple[int, bytes]]
Get = Callable[[str, dict[str, str]], tuple[int, bytes]]


def _http(method: str) -> Callable[[str, dict[str, str]], tuple[int, bytes]]:
    def call(url: str, headers: dict[str, str]) -> tuple[int, bytes]:
        data = b"{}" if method == "POST" else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:  # noqa: S310 - fixed hosts
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    return call


def emit(severity: str, event: str, message: str, **fields: object) -> None:
    line = {"severity": severity, "event": event, "message": message, **fields}
    print(json.dumps(line), flush=True)


def run_probe(environ: dict[str, str] | os._Environ[str] = os.environ) -> int:
    """Run the failover probe as __main__ and return its exit code; never raises."""
    try:
        if "PROBE_SRC_B64" in environ:
            source = base64.b64decode(environ["PROBE_SRC_B64"])
        else:
            source = Path(PROBE_PATH).read_bytes()
        code = compile(source, PROBE_PATH, "exec")
        exec(code, {"__name__": "__main__", "__file__": PROBE_PATH})  # noqa: S102 - our own script
    except SystemExit as exc:
        if exc.code is None:
            return 0
        return exc.code if isinstance(exc.code, int) else 1
    except BaseException:  # the probe must not stop the second check from starting
        traceback.print_exc()  # stderr: severity ERROR, the failover alert fires as intended
        return 1
    return 0


def start_job(project: str, region: str, job: str, get: Get, post: Post) -> bool:
    """Start a Cloud Run job execution (do not wait for it). Logs the outcome; never raises."""
    try:
        status, body = get(TOKEN_URL, {"Metadata-Flavor": "Google"})
        if status != 200:
            raise RuntimeError(f"metadata token HTTP {status}")
        token = json.loads(body)["access_token"]
        url = f"https://run.googleapis.com/v2/projects/{project}/locations/{region}/jobs/{job}:run"
        status, body = post(
            url, {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        )
        if status != 200:
            raise RuntimeError(f"jobs.run HTTP {status}: {body[:200]!r}")
        operation = json.loads(body).get("name", "")
        emit("INFO", "chained_job_started", f"started {job}", job=job, operation=operation)
        return True
    except Exception as exc:  # report, never mask the probe's own result
        emit("WARNING", "chained_job_start_failed", f"could not start {job}: {exc}", job=job)
        return False


def main(
    environ: dict[str, str] | os._Environ[str] = os.environ,
    get: Get | None = None,
    post: Post | None = None,
) -> int:
    rc = run_probe(environ)
    chain_job = environ.get("CHAIN_JOB", "")
    if chain_job:
        start_job(
            environ.get("CHAIN_PROJECT", ""),
            environ.get("CHAIN_REGION", ""),
            chain_job,
            get or _http("GET"),
            post or _http("POST"),
        )
    else:
        emit("WARNING", "chained_job_start_failed", "CHAIN_JOB is not set; nothing started")
    return rc


if __name__ == "__main__":
    sys.exit(main())
