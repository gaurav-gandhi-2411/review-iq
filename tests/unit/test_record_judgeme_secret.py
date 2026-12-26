"""The recorder's Secret Manager path: the token is read into memory, never printed, and a gcloud failure
reports only the exit code (S36)."""

from __future__ import annotations

import subprocess
from types import SimpleNamespace

import pytest
from scripts import record_judgeme_fixture as rec

FAKE = "fake-token-value-123"


def test_token_from_secret_pins_project_and_account(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict = {}

    def fake_run(cmd, **kw):  # type: ignore[no-untyped-def]
        seen["cmd"], seen["kw"] = cmd, kw
        return SimpleNamespace(returncode=0, stdout=FAKE + "\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert rec.token_from_secret("judgeme-test-token") == FAKE
    assert "--secret=judgeme-test-token" in seen["cmd"]
    assert "--project=reviewiq-prod-260813" in seen["cmd"]
    assert "--account=gaurav.gandhi1129@gmail.com" in seen["cmd"]
    assert seen["kw"]["capture_output"] is True


def test_secret_failure_does_not_leak_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **kw: SimpleNamespace(returncode=1, stdout="", stderr=f"denied {FAKE}"),
    )  # fmt: skip
    with pytest.raises(RuntimeError) as e:
        rec.token_from_secret("judgeme-test-token")
    assert FAKE not in str(e.value)
    assert "exit 1" in str(e.value)


def test_main_never_prints_token(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path
) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(rec, "token_from_secret", lambda name: FAKE)

    async def fake_record(shop, token, pages, per_page):  # type: ignore[no-untyped-def]
        assert token == FAKE
        return {"shop_domain": "REDACTED", "requests": []}

    monkeypatch.setattr(rec, "record", fake_record)
    out = tmp_path / "rec.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "rec",
            "--secret",
            "judgeme-test-token",
            "--shop",
            "demo-store.myshopify.com",
            "--out",
            str(out),
        ],
    )
    assert rec.main() == 0
    printed = capsys.readouterr()
    assert FAKE not in printed.out + printed.err
    assert FAKE not in out.read_text(encoding="utf-8")
