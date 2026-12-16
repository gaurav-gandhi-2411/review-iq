from __future__ import annotations

from datetime import date

import pytest
from scripts import npm_audit_gate
from scripts.npm_audit_gate import evaluate

OK_DAY = date(2026, 10, 5)
# A synthetic allowlisted advisory: the real allowlist is empty since S36 (braces was withdrawn), and
# the expiry mechanism must stay tested for the next entry.
ADV = "GHSA-test-0000-0000"
LISTED = {
    "severity": "high",
    "via": [{"url": f"https://github.com/advisories/{ADV}", "title": "listed"}],
}
TRANSITIVE = {"severity": "high", "via": ["listed"]}


@pytest.fixture
def one_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(npm_audit_gate, "ALLOWLIST", {ADV: (date(2026, 12, 31), "test entry")})


def test_live_allowlist_is_empty_after_braces_withdrawal() -> None:
    assert npm_audit_gate.ALLOWLIST == {}


def test_withdrawn_braces_advisory_now_fails_if_it_ever_reappears() -> None:
    braces = {
        "severity": "high",
        "via": [{"url": "https://github.com/advisories/GHSA-vfj7-8cjw-p6xm", "title": "braces"}],
    }
    problems = evaluate({"vulnerabilities": {"braces": braces}}, OK_DAY)
    assert problems and "GHSA-vfj7-8cjw-p6xm" in problems[0]


@pytest.mark.usefixtures("one_entry")
def test_allowlisted_advisory_and_its_transitives_pass() -> None:
    audit = {"vulnerabilities": {"listed": LISTED, "micromatch": TRANSITIVE}}
    assert evaluate(audit, OK_DAY) == []


def test_unknown_high_advisory_fails() -> None:
    other = {
        "severity": "high",
        "via": [{"url": "https://github.com/advisories/GHSA-aaaa-bbbb-cccc"}],
    }
    problems = evaluate({"vulnerabilities": {"x": other}}, OK_DAY)
    assert problems and "GHSA-aaaa-bbbb-cccc" in problems[0]


@pytest.mark.usefixtures("one_entry")
def test_allowlist_expires() -> None:
    problems = evaluate({"vulnerabilities": {"listed": LISTED}}, date(2027, 1, 1))
    assert problems and "expired" in problems[0]


def test_moderate_ignored_and_garbage_fails_closed() -> None:
    assert evaluate({"vulnerabilities": {"m": {"severity": "moderate", "via": []}}}, OK_DAY) == []
    assert evaluate({"error": {"code": "ENOAUDIT"}}, OK_DAY)
    assert evaluate({"vulnerabilities": {"z": {"severity": "critical", "via": []}}}, OK_DAY)
