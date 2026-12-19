from __future__ import annotations

import base64
import json

import pytest
from scripts import run_probe_then_start_job as chain

TOKEN_OK = (200, json.dumps({"access_token": "t0k", "expires_in": 3599}).encode())
RUN_OK = (200, json.dumps({"name": "projects/p/locations/r/operations/op-1"}).encode())


def b64(src: str) -> str:
    return base64.b64encode(src.encode()).decode()


class Http:
    def __init__(self, get: tuple[int, bytes] = TOKEN_OK, post: tuple[int, bytes] = RUN_OK):
        self.get_resp, self.post_resp = get, post
        self.posts: list[tuple[str, dict[str, str]]] = []

    def get(self, url: str, headers: dict[str, str]) -> tuple[int, bytes]:
        assert headers == {"Metadata-Flavor": "Google"}
        return self.get_resp

    def post(self, url: str, headers: dict[str, str]) -> tuple[int, bytes]:
        self.posts.append((url, headers))
        return self.post_resp


def env(probe_src: str) -> dict[str, str]:
    return {
        "PROBE_SRC_B64": b64(probe_src),
        "CHAIN_JOB": "workflow-staleness",
        "CHAIN_PROJECT": "proj",
        "CHAIN_REGION": "asia-south1",
    }


def events(capsys: pytest.CaptureFixture[str]) -> list[dict]:
    out = []
    for line in capsys.readouterr().out.splitlines():
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


@pytest.mark.parametrize(
    ("probe_src", "expected_rc"),
    [
        ("raise SystemExit(0)", 0),
        ("raise SystemExit(1)", 1),
        ("raise SystemExit(None)", 0),
        ("x = 1", 0),
        ("raise RuntimeError('probe crashed')", 1),
        ("this is not python", 1),
    ],
)
def test_staleness_job_starts_whatever_the_probe_did(
    probe_src: str, expected_rc: int, capsys: pytest.CaptureFixture[str]
) -> None:
    http = Http()
    assert chain.main(env(probe_src), http.get, http.post) == expected_rc
    assert len(http.posts) == 1
    url, headers = http.posts[0]
    assert url == (
        "https://run.googleapis.com/v2/projects/proj/locations/asia-south1/jobs/"
        "workflow-staleness:run"
    )
    assert headers["Authorization"] == "Bearer t0k"
    started = [e for e in events(capsys) if e["event"] == "chained_job_started"]
    assert started and started[0]["severity"] == "INFO"


def test_probe_runs_as_main(capsys: pytest.CaptureFixture[str]) -> None:
    http = Http()
    src = "import sys\nprint('PROBE_NAME', __name__)\nraise SystemExit(0)"
    assert chain.main(env(src), http.get, http.post) == 0
    assert "PROBE_NAME __main__" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("get", "post"),
    [
        ((500, b"metadata down"), RUN_OK),
        (TOKEN_OK, (403, b"permission denied")),
        (TOKEN_OK, (200, b"not json")),
        ((200, b"{}"), RUN_OK),  # token response without access_token
    ],
)
@pytest.mark.parametrize("probe_rc", [0, 1])
def test_start_failure_is_a_warning_and_keeps_the_probe_exit_code(
    get: tuple[int, bytes],
    post: tuple[int, bytes],
    probe_rc: int,
    capsys: pytest.CaptureFixture[str],
) -> None:
    http = Http(get, post)
    assert chain.main(env(f"raise SystemExit({probe_rc})"), http.get, http.post) == probe_rc
    failed = [e for e in events(capsys) if e["event"] == "chained_job_start_failed"]
    assert len(failed) == 1
    # WARNING, never ERROR: an ERROR line would fire the "Failover probe failing" alert.
    assert failed[0]["severity"] == "WARNING"


def test_start_exception_is_contained(capsys: pytest.CaptureFixture[str]) -> None:
    def boom(url: str, headers: dict[str, str]) -> tuple[int, bytes]:
        raise OSError("network unreachable")

    assert chain.main(env("raise SystemExit(0)"), boom, boom) == 0
    assert events(capsys)[-1]["event"] == "chained_job_start_failed"


def test_missing_chain_job_is_reported(capsys: pytest.CaptureFixture[str]) -> None:
    http = Http()
    e = env("raise SystemExit(0)")
    del e["CHAIN_JOB"]
    assert chain.main(e, http.get, http.post) == 0
    assert http.posts == []
    assert events(capsys)[-1]["event"] == "chained_job_start_failed"
