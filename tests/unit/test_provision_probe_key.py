"""scripts/provision_probe_key.py: the raw key reaches Secret Manager on stdin only, never argv/output."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import provision_probe_key as ppk  # noqa: E402

RAW_KEY = "riq_live_SYNTHETICtestkeyvalue0123456789"
ORG = "11111111-1111-1111-1111-111111111111"


class FakeRunner:
    def __init__(self, secret_exists: bool = False) -> None:
        self.calls: list[tuple[list[str], str | None]] = []
        self.secret_exists = secret_exists

    def __call__(self, argv: list[str], stdin: str | None) -> tuple[int, str]:
        self.calls.append((argv, stdin))
        if argv[:3] == ["gcloud", "auth", "print-identity-token"]:
            return 0, "id-token-xyz\n"
        if argv[:3] == ["gcloud", "secrets", "describe"]:
            return (0, "") if self.secret_exists else (1, "NOT_FOUND")
        if argv[:4] == ["gcloud", "secrets", "versions", "access"]:
            return 0, "postgresql://synthetic\n"
        return 0, "Created version [1]."


def make_post(org_status: int = 201) -> tuple[list[tuple[str, dict[str, str], bytes]], ppk.Http]:
    seen: list[tuple[str, dict[str, str], bytes]] = []

    def post(
        method: str, url: str, headers: dict[str, str], body: bytes | None
    ) -> tuple[int, bytes]:
        seen.append((url, headers, body or b""))
        if url.endswith("/admin/organizations"):
            return org_status, json.dumps({"id": ORG}).encode()
        return 201, json.dumps({"id": "key-1", "raw_key": RAW_KEY}).encode()

    return seen, post


def test_key_goes_to_secret_manager_on_stdin_only(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner()
    seen, post = make_post()
    result = ppk.provision("pw", None, retained=False, runner=runner, post=post)
    assert result == {"org_id": ORG, "key_id": "key-1", "secret": "probe-api-key (new secret)"}
    store = [c for c in runner.calls if "create" in c[0] and "secrets" in c[0]]
    assert len(store) == 1 and store[0][1] == RAW_KEY and "--data-file=-" in store[0][0]
    for argv, _ in runner.calls:
        assert RAW_KEY not in " ".join(argv)
        assert "--account=gaurav.gandhi1129@gmail.com" in argv
    assert RAW_KEY not in capsys.readouterr().out + json.dumps(result)


def test_existing_secret_gets_a_new_version() -> None:
    runner = FakeRunner(secret_exists=True)
    _, post = make_post()
    result = ppk.provision("pw", None, retained=False, runner=runner, post=post)
    assert result["secret"] == "probe-api-key (new version)"
    assert any(
        c[0][:4] == ["gcloud", "secrets", "versions", "add"] and c[1] == RAW_KEY
        for c in runner.calls
    )


def test_iam_token_and_basic_auth_travel_in_separate_headers() -> None:
    seen, post = make_post()
    ppk.provision("pw", None, retained=False, runner=FakeRunner(), post=post)
    headers = seen[0][1]
    assert headers["X-Serverless-Authorization"] == "Bearer id-token-xyz"
    assert headers["Authorization"].startswith("Basic ")
    assert json.loads(seen[0][2]) == {
        "name": "synthetic-probe",
        "slug": "synthetic-probe",
        "plan": "free",
    }
    assert json.loads(seen[1][2]) == {"name": "probe", "quota": 50}


def test_existing_org_stops_with_a_reuse_hint() -> None:
    _, post = make_post(org_status=409)
    with pytest.raises(ppk.ProvisionError, match="--org-id"):
        ppk.provision("pw", None, retained=False, runner=FakeRunner(), post=post)


def test_reuse_org_id_skips_creation() -> None:
    seen, post = make_post()
    ppk.provision("pw", ORG, retained=False, runner=FakeRunner(), post=post)
    assert [u for u, _, _ in seen] == [f"{ppk.ADMIN_URL}/admin/organizations/{ORG}/keys"]


def test_set_retained_updates_exactly_the_probe_org(monkeypatch: pytest.MonkeyPatch) -> None:
    executed: list[tuple[str, tuple[str, str]]] = []

    class Cur:
        rowcount = 1

        def __enter__(self) -> Cur:
            return self

        def __exit__(self, *a: object) -> None:
            return None

        def execute(self, sql: str, params: tuple[str, str]) -> None:
            executed.append((sql, params))

    class Conn:
        def __enter__(self) -> Conn:
            return self

        def __exit__(self, *a: object) -> None:
            return None

        def cursor(self) -> Cur:
            return Cur()

        def close(self) -> None:
            return None

    monkeypatch.setitem(sys.modules, "psycopg2", types.SimpleNamespace(connect=lambda url: Conn()))
    ppk.set_retained(ORG, FakeRunner())
    sql, params = executed[0]
    assert "retention_mode = 'retained'" in sql and "retention_days = 30" in sql
    assert params == (ORG, "synthetic-probe")


def test_failed_store_never_echoes_gcloud_output() -> None:
    def runner(argv: list[str], stdin: str | None) -> tuple[int, str]:
        if argv[:3] == ["gcloud", "auth", "print-identity-token"]:
            return 0, "tok"
        if "describe" in argv:
            return 1, ""
        return 1, f"error mentioning {stdin}"

    _, post = make_post()
    with pytest.raises(ppk.ProvisionError) as exc:
        ppk.provision("pw", None, retained=False, runner=runner, post=post)
    assert RAW_KEY not in str(exc.value)
