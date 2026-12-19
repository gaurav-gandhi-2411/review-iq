"""Unit-test fixtures shared across tests/unit."""

from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from pathlib import Path

import pytest

# Modules that drive the alert engine / digest senders with a mocked recipient lookup. The
# senders now also consult public.email_suppressions (bounce/complaint webhook); these tests
# have no database, and the real lookup fails closed, so it is stubbed to "not suppressed".
# Suppression behaviour itself is covered in test_resend_webhook.py.
_SENDER_TEST_MODULES = frozenset(
    {
        "test_alert_engine",
        "test_alert_wiring",
        "test_digest",
        "test_internal_digest",
        "test_urgent_coalescing",
        "test_weekly_digest",
    }
)


_REAL_CASSETTES = Path(__file__).resolve().parents[2] / "eval" / "cassettes" / "cassettes.json"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "missing"


@pytest.fixture(autouse=True)
def _restore_cassette_mode() -> Iterator[None]:
    """Undo any EVAL_CASSETTE_MODE change a test (or a module it imports) made directly.

    Some eval scripts set os.environ["EVAL_CASSETTE_MODE"] at import time; monkeypatch cannot
    undo a write it did not make. A leaked "record" makes later provider tests write cassettes.
    """
    before = os.environ.get("EVAL_CASSETTE_MODE")
    yield
    if before is None:
        os.environ.pop("EVAL_CASSETTE_MODE", None)
    else:
        os.environ["EVAL_CASSETTE_MODE"] = before


@pytest.fixture(autouse=True, scope="session")
def _real_cassettes_untouched() -> Iterator[None]:
    """Fail the run if any unit test wrote the committed CI cassette store."""
    before = _digest(_REAL_CASSETTES)
    yield
    after = _digest(_REAL_CASSETTES)
    assert after == before, (
        f"a unit test modified {_REAL_CASSETTES}; tests must patch "
        "app.core.providers.cassette.CASSETTES_PATH to a tmp path"
    )


@pytest.fixture(autouse=True)
def _stub_email_suppression_lookup(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    if request.module.__name__.rsplit(".", 1)[-1] in _SENDER_TEST_MODULES:
        monkeypatch.setattr("app.core.alerts.storage.is_email_suppressed_pg", lambda _email: False)
    yield
