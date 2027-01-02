"""Kill-switch Cloud Function.

Triggered by a Pub/Sub budget alert. When spend reaches the budget, this function disables
billing on every project listed in TARGET_PROJECT_IDS (default: GCP_PROJECT_ID alone), which
stops all paid services immediately.

Fire rule: (budgetAmount > 0 and costAmount >= budgetAmount) OR alertThresholdExceeded >= 1.0.
The cost comparison exists because the account-wide budget only defines 25% and 50% thresholds,
so alertThresholdExceeded never reaches 1.0 there; the regular budget notifications still carry
the current costAmount and budgetAmount several times a day.

DRY_RUN=true (env) or Pub/Sub message attribute killswitch_dry_run=true -> logs intent only.
The attribute can only make the run safer; it never overrides DRY_RUN=true.
"""

from __future__ import annotations

import base64
import json
import math
import os
import sys
from datetime import UTC, datetime

_PROJECT_ID = os.environ["GCP_PROJECT_ID"]
_DRY_RUN = os.environ.get("DRY_RUN", "true").lower() == "true"
_TARGETS_RAW = os.environ.get("TARGET_PROJECT_IDS", "")

# Threshold at which billing is disabled (1.0 = 100% of budget spent).
_KILL_THRESHOLD = 1.0


def parse_target_projects(raw: str, home: str) -> list[str]:
    """Split a comma-separated project list: trim, drop empties, de-dupe keeping order.

    An empty result falls back to the home project alone.
    """
    seen: dict[str, None] = {}
    for part in raw.split(","):
        project = part.strip()
        if project:
            seen.setdefault(project, None)
    return list(seen) or [home]


def detach_order(targets: list[str], home: str) -> list[str]:
    """Targets in listed order with the home project last (detaching it stops this function)."""
    return [p for p in targets if p != home] + ([home] if home in targets else [])


def _num(payload: dict, key: str) -> float | None:
    """Return a finite float for payload[key]; None if absent; raise ValueError if malformed."""
    if key not in payload or payload[key] is None:
        return None
    value = float(payload[key])
    if not math.isfinite(value):
        raise ValueError(f"{key} is not finite")
    return value


def _decide(cost: float | None, budget: float | None, threshold: float | None) -> str | None:
    """Return the reason to fire, or None."""
    if budget is not None and budget > 0 and cost is not None and cost >= budget:
        return "cost_ge_budget"
    if threshold is not None and threshold >= _KILL_THRESHOLD:
        return "threshold_ge_1"
    return None


def kill_billing(event: dict, context: object) -> None:  # noqa: ARG001
    """Background Cloud Function — Pub/Sub trigger.

    Args:
        event: Pub/Sub message dict with base64-encoded 'data' and optional 'attributes'.
        context: Cloud Functions event metadata (unused).
    """
    try:
        payload = json.loads(base64.b64decode(event["data"]).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("payload is not a JSON object")
        cost_amount = _num(payload, "costAmount")
        budget_amount = _num(payload, "budgetAmount")
        threshold = _num(payload, "alertThresholdExceeded")
    except (KeyError, ValueError, TypeError) as exc:  # includes bad base64/JSON/UTF-8
        print(f"[kill-switch] unparseable alert ({type(exc).__name__}: {exc}) — no action taken")
        return

    currency = payload.get("currencyCode", "USD")
    budget_name = payload.get("budgetDisplayName", "unknown")
    print(
        f"[kill-switch] alert received — budget='{budget_name}' "
        f"cost={cost_amount} {currency} / {budget_amount} {currency} threshold={threshold}"
    )

    reason = _decide(cost_amount, budget_amount, threshold)
    if reason is None:
        print("[kill-switch] cost below budget and threshold below 100% — no action taken")
        return
    print(f"[kill-switch] firing, reason={reason}")

    attributes = event.get("attributes") or {}
    if _DRY_RUN:
        dry_run_source = "env"
    elif str(attributes.get("killswitch_dry_run", "")).strip().lower() == "true":
        dry_run_source = "attribute"
    else:
        dry_run_source = "none"
    dry_run = dry_run_source != "none"

    order = detach_order(parse_target_projects(_TARGETS_RAW, _PROJECT_ID), _PROJECT_ID)

    # Distinct, greppable marker so a billing-disabled project can always be traced back to
    # this automation rather than a human action — the two look identical from the project's
    # side otherwise, which made 2026-08-12's outages harder to diagnose than they needed to be.
    # Printed to stderr (Cloud Functions gen1 maps stderr to ERROR severity) so it surfaces in
    # any log-based alerting policy without extra configuration.
    alert_line = "AUTOMATED_KILLSWITCH_FIRED " + json.dumps(
        {
            "project": _PROJECT_ID,
            "projects": order,
            "budget_name": budget_name,
            "cost_amount": cost_amount,
            "budget_amount": budget_amount,
            "currency": currency,
            "threshold": threshold,
            "reason": reason,
            "dry_run": dry_run,
            "dry_run_source": dry_run_source,
            "action": "would_disable_billing" if dry_run else "disabled_billing",
            "fired_at": datetime.now(UTC).isoformat(),
        }
    )
    print(alert_line, file=sys.stderr)

    if dry_run:
        for project in order:
            print(f"KILLSWITCH_DRY_RUN would_detach project={project}")
        return

    # Imported here (not at module top) so dry-run/no-fire paths never build a client and the
    # module imports in tests without google-cloud-billing installed.
    from google.cloud import billing_v1

    client = billing_v1.CloudBillingClient()
    detached: list[str] = []
    for project in order:
        try:
            client.update_project_billing_info(
                name=f"projects/{project}",
                project_billing_info=billing_v1.ProjectBillingInfo(billing_account_name=""),
            )
            detached.append(project)
            print(f"KILLSWITCH_DETACHED project={project}")
        except Exception as exc:  # noqa: BLE001 — one failure must not stop the other projects
            print(
                f"KILLSWITCH_DETACH_FAILED project={project} error={type(exc).__name__}: {exc}",
                file=sys.stderr,
            )
    print(
        "AUTOMATED_KILLSWITCH_FIRED "
        + json.dumps(
            {
                "project": _PROJECT_ID,
                "projects": order,
                "detached": detached,
                "action": "disabled_billing",
                "confirmed": len(detached) == len(order),
                "fired_at": datetime.now(UTC).isoformat(),
            }
        ),
        file=sys.stderr,
    )
