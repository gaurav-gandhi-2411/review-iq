"""Unit tests for the budget kill-switch Cloud Function (ops/budget-killswitch/function)."""

from __future__ import annotations

import base64
import importlib.util
import json
import sys
import types
from pathlib import Path
from typing import Any

import pytest

_MAIN = Path(__file__).resolve().parents[2] / "ops" / "budget-killswitch" / "function" / "main.py"
_TARGETS = (
    "reviewiq-prod-260813,dealhunter-prod-260812,stylemaitri-prod-260813,triageiq-prod-260812"
)
_HOME = "reviewiq-prod-260813"


class _FakeBilling:
    """Stand-in for google.cloud.billing_v1 recording every call."""

    def __init__(self, fail: set[str] | None = None) -> None:
        self.constructed = 0
        self.calls: list[str] = []
        self.fail = fail or set()
        outer = self

        class CloudBillingClient:
            def __init__(self) -> None:
                outer.constructed += 1

            def update_project_billing_info(self, name: str, project_billing_info: Any) -> str:
                project = name.removeprefix("projects/")
                if project in outer.fail:
                    raise PermissionError(f"denied {project}")
                outer.calls.append(project)
                return "ok"

        class ProjectBillingInfo:
            def __init__(self, billing_account_name: str) -> None:
                self.billing_account_name = billing_account_name

        self.CloudBillingClient = CloudBillingClient
        self.ProjectBillingInfo = ProjectBillingInfo


def _load(monkeypatch: pytest.MonkeyPatch, fake: _FakeBilling, **env: str | None) -> Any:
    """Load main.py fresh with env set and a fake billing_v1 injected."""
    monkeypatch.setenv("GCP_PROJECT_ID", _HOME)
    monkeypatch.delenv("TARGET_PROJECT_IDS", raising=False)
    monkeypatch.setenv("DRY_RUN", "false")
    for key, value in env.items():
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)
    google = types.ModuleType("google")
    cloud = types.ModuleType("google.cloud")
    cloud.billing_v1 = fake  # type: ignore[attr-defined]
    google.cloud = cloud  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.billing_v1", fake)  # type: ignore[arg-type]
    spec = importlib.util.spec_from_file_location("killswitch_main_under_test", _MAIN)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _event(payload: dict | str, attributes: dict | None = None) -> dict:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    event: dict = {"data": base64.b64encode(text.encode()).decode()}
    if attributes is not None:
        event["attributes"] = attributes
    return event


def test_below_budget_no_threshold_key_no_call(monkeypatch, capsys) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event({"costAmount": 50, "budgetAmount": 200}), None)
    assert fake.constructed == 0 and fake.calls == []


def test_cost_ge_budget_fires_without_threshold_key(monkeypatch, capsys) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event({"costAmount": 200, "budgetAmount": 200}), None)
    assert len(fake.calls) == 4
    assert "reason=cost_ge_budget" in capsys.readouterr().out


def test_threshold_one_fires_with_cost_below_budget(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(
        _event({"costAmount": 10, "budgetAmount": 200, "alertThresholdExceeded": 1.0}), None
    )
    assert len(fake.calls) == 4


def test_env_dry_run_no_client_four_lines(monkeypatch, capsys) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS, DRY_RUN="true")
    mod.kill_billing(_event({"costAmount": 300, "budgetAmount": 200}), None)
    out = capsys.readouterr()
    assert fake.constructed == 0 and fake.calls == []
    assert out.out.count("KILLSWITCH_DRY_RUN would_detach project=") == 4
    assert '"dry_run_source": "env"' in out.err


def test_attribute_dry_run_with_env_false(monkeypatch, capsys) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS, DRY_RUN="false")
    mod.kill_billing(
        _event({"costAmount": 300, "budgetAmount": 200}, {"killswitch_dry_run": "true"}), None
    )
    out = capsys.readouterr()
    assert fake.constructed == 0
    assert out.out.count("would_detach") == 4
    assert '"dry_run_source": "attribute"' in out.err


def test_attribute_false_does_not_override_env_true(monkeypatch, capsys) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS, DRY_RUN="true")
    mod.kill_billing(
        _event({"costAmount": 300, "budgetAmount": 200}, {"killswitch_dry_run": "false"}), None
    )
    assert fake.constructed == 0
    assert capsys.readouterr().out.count("would_detach") == 4


def test_home_project_detached_last(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event({"costAmount": 300, "budgetAmount": 200}), None)
    assert fake.calls[-1] == _HOME
    assert fake.calls[:3] == [
        "dealhunter-prod-260812",
        "stylemaitri-prod-260813",
        "triageiq-prod-260812",
    ]


def test_home_not_in_targets_is_not_detached(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS="other-a, other-b")
    mod.kill_billing(_event({"costAmount": 300, "budgetAmount": 200}), None)
    assert fake.calls == ["other-a", "other-b"]


def test_one_failure_does_not_stop_others(monkeypatch, capsys) -> None:
    fake = _FakeBilling(fail={"dealhunter-prod-260812"})
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event({"costAmount": 300, "budgetAmount": 200}), None)
    out = capsys.readouterr()
    assert fake.calls == ["stylemaitri-prod-260813", "triageiq-prod-260812", _HOME]
    assert "KILLSWITCH_DETACH_FAILED project=dealhunter-prod-260812" in out.err
    assert "error=PermissionError: denied dealhunter-prod-260812" in out.err
    assert out.out.count("KILLSWITCH_DETACHED project=") == 3


def test_unset_targets_defaults_to_home_only(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake)
    mod.kill_billing(_event({"costAmount": 300, "budgetAmount": 200}), None)
    assert fake.calls == [_HOME]


def test_parse_whitespace_empty_and_duplicates(monkeypatch) -> None:
    mod = _load(monkeypatch, _FakeBilling())
    assert mod.parse_target_projects(" a , b,, a ,c ,", "home") == ["a", "b", "c"]
    assert mod.parse_target_projects(" , ", "home") == ["home"]


@pytest.mark.parametrize(
    "data",
    [
        "not json at all",
        '{"costAmount": "abc", "budgetAmount": 200}',
        '{"costAmount": 300, "budgetAmount": "abc"}',
        '{"costAmount": 300, "budgetAmount": 200, "alertThresholdExceeded": "x"}',
        "[1, 2]",
    ],
)
def test_malformed_payloads_do_not_fire_or_crash(monkeypatch, data: str) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event(data), None)
    assert fake.constructed == 0 and fake.calls == []


def test_missing_data_key_does_not_crash(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake)
    mod.kill_billing({}, None)
    assert fake.constructed == 0


def test_zero_budget_cost_rule_does_not_fire(monkeypatch) -> None:
    fake = _FakeBilling()
    mod = _load(monkeypatch, fake, TARGET_PROJECT_IDS=_TARGETS)
    mod.kill_billing(_event({"costAmount": 5, "budgetAmount": 0}), None)
    assert fake.constructed == 0 and fake.calls == []
