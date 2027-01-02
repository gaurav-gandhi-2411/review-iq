"""Ops endpoints: /health and /metrics.

/health actively probes the configured database to surface real outages.
The default check avoids calling LLM providers (uptime pollers hit /health
frequently; a live LLM call on every poll would drain Groq's free-tier daily
cap).  A REAL provider reachability probe is available behind ?deep=1.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
from typing import Any

import structlog
from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse
from starlette import status

from app.core.config import get_settings
from app.core.db_pool import pooled_connection

log = structlog.get_logger(__name__)

router = APIRouter(tags=["ops"])

# Public URLs surfaced by GET /. Fixed constants, not settings: they are the product's own
# canonical addresses and must not vary per deploy.
_SITE_URL = "https://samidhareviews.xyz"
_PRIVACY_URL = "https://github.com/gaurav-gandhi-2411/review-iq/blob/main/legal/privacy-policy.md"


# Separate router: main.py mounts it on Cloud Run only. On hf-spaces/local, GET / is the v1 HTML
# dashboard (dashboard_router) and must not be shadowed.
root_router = APIRouter()


@root_router.get("/", include_in_schema=False)
async def root(request: Request) -> dict[str, Any]:
    """Unauthenticated service index: name, version, deployed commit and public links.

    GIT_SHA is set by the deploy workflow (--update-env-vars) to the commit being deployed;
    "unknown" means this revision was not deployed by CI (local run, or pre-dating this field).
    """
    return {
        "name": "Samidha Reviews API",
        "version": request.app.version,
        "commit": os.environ.get("GIT_SHA", "unknown"),
        "description": "Review intelligence for Indian e-commerce: sentiment and urgency "
        "extraction for English and Hinglish customer reviews.",
        "links": {
            "docs": "/docs",
            "health": "/health",
            "site": _SITE_URL,
            "privacy": _PRIVACY_URL,
        },
    }


# ---------------------------------------------------------------------------
# Internal DB ping helpers
# ---------------------------------------------------------------------------

_DB_PING_TIMEOUT_SECONDS = 2  # SQLite (local) path: short-circuit so /health never hangs

# Postgres budget history: the original 2s connect / 3s outer guard sat only ~1.2s above the
# measured healthy ping (median 1.77s, min 1.74s over 19,745 Cloud Monitoring probes,
# 2026-10-10..12). One lost SYN (+1.0s) was survivable (14 pings landed at 2.0-2.8s), but a
# second stall was reported as a DB outage (23 x 503 at exactly 3.00s). The outer guard stays
# below the uptime check's 10s timeout so a real outage still answers 503, not a probe timeout.
_PG_PING_CONNECT_TIMEOUT_SECONDS = 6
_PG_PING_TIMEOUT_SECONDS = 8  # outer guard; must stay < the 10s uptime-check timeout
_PG_PING_SLOW_SECONDS = 2.5  # healthy median is ~1.8s; above this log health.db_slow


async def _ping_postgres(dsn: str) -> None:
    """Perform a cheap SELECT 1 against Postgres with a hard timeout.

    Raises on any connection or query error.  Uses psycopg2 via
    asyncio.to_thread so it does not block the event loop.

    On failure the exception gains a ``ping_diag`` dict (stage reached, connect_ms,
    elapsed_ms): an asyncio timeout stringifies to "", which left every db_timeout event
    undiagnosable. health() logs it.

    _set_tenant() EXEMPT (BYPASSRLS remediation, 2c): `SELECT 1` touches no table and
    reads no tenant data -- there is no RLS-governed row for a tenant context to scope.
    Every other public.* call site in this codebase must call _set_tenant() or carry an
    equivalent documented exemption; this is the health-check exemption.
    """
    t0 = time.perf_counter()
    diag: dict[str, Any] = {"stage": "connect"}

    def _sync_ping() -> None:
        # No _set_tenant() needed: SELECT 1 touches no table, so RLS/tenant-scoping is
        # not applicable -- this connection never reads org-scoped data (BYPASSRLS
        # remediation audit, 2026-08-01: intentional, not an oversight).
        # S23: borrow from the shared pool; validate=True makes the borrow itself the ping
        # (one autocommit SELECT 1 round trip on a reused connection, ~0.22 s, versus a new
        # connection at p50 1.77 s). The "connect" stage therefore covers borrow + validation.
        with pooled_connection(
            dsn, validate=True, connect_timeout=_PG_PING_CONNECT_TIMEOUT_SECONDS
        ):
            diag["connect_ms"] = round((time.perf_counter() - t0) * 1000)
            diag["stage"] = "done"

    try:
        await asyncio.wait_for(asyncio.to_thread(_sync_ping), timeout=_PG_PING_TIMEOUT_SECONDS)
    except Exception as exc:
        diag["elapsed_ms"] = round((time.perf_counter() - t0) * 1000)
        exc.ping_diag = dict(diag)  # type: ignore[attr-defined]  # read back in health()
        raise
    elapsed = time.perf_counter() - t0
    if elapsed > _PG_PING_SLOW_SECONDS:
        log.warning(
            "health.db_slow",
            elapsed_ms=round(elapsed * 1000),
            connect_ms=diag.get("connect_ms"),
        )


async def _ping_sqlite(db_url: str) -> None:
    """Perform a cheap SELECT 1 against the local SQLite file.

    Raises on any error (e.g., corrupt file, path not writable).
    """
    import aiosqlite

    # sqlite+aiosqlite:///./path  →  strip driver prefix
    path = db_url.replace("sqlite+aiosqlite:///", "")

    async def _do_ping() -> None:
        async with aiosqlite.connect(path) as db:
            await db.execute("SELECT 1")

    await asyncio.wait_for(_do_ping(), timeout=_DB_PING_TIMEOUT_SECONDS)


def _safe_reason(exc: Exception, *, kind: str) -> str:
    """Map an exception to a fixed, non-sensitive reason code for the public response body.

    Connection-failure messages (psycopg2/aiosqlite/httpx) often lead with the DSN,
    hostname, or port — truncating to 200 chars (the previous approach) doesn't
    guarantee those leading bytes are excluded. Return only a fixed code here; the
    full exception goes to structured logs (server-side only) via the caller.
    """
    name = type(exc).__name__
    if "Timeout" in name:
        return f"{kind}_timeout"
    if "Operational" in name or "Connect" in name or "Connection" in name:
        return f"{kind}_connection_failed"
    if "Auth" in name or "Permission" in name:
        return f"{kind}_auth_failed"
    return f"{kind}_unreachable"


async def _ping_db() -> tuple[str, str | None, Exception | None]:
    """Ping the right DB backend based on current settings.

    Returns:
        ("ok", None, None)                 — DB is reachable.
        ("unreachable", safe_reason, exc)   — DB is down; safe_reason is response-safe,
                                               exc is the full exception for logging only.
    """
    settings = get_settings()

    # v2/cloud-run path: Postgres via supabase_database_url
    if settings.supabase_database_url:
        try:
            await _ping_postgres(settings.supabase_database_url)
            return "ok", None, None
        except Exception as exc:  # noqa: BLE001
            return "unreachable", _safe_reason(exc, kind="db"), exc

    # v1/local path: SQLite
    db_url = settings.database_url
    try:
        await _ping_sqlite(db_url)
        return "ok", None, None
    except Exception as exc:  # noqa: BLE001
        return "unreachable", _safe_reason(exc, kind="db"), exc


# ---------------------------------------------------------------------------
# Provider status helpers (credential-presence check; no network call)
# ---------------------------------------------------------------------------


def _provider_status_shallow() -> str:
    """Return 'configured' when a provider credential is present, else 'not_configured'.

    Deliberately avoids any network call — uptime pollers hit /health many
    times per minute; a live LLM call on every poll would drain the Groq
    free-tier daily cap and introduce latency variance into the health probe.
    """
    settings = get_settings()
    return "configured" if settings.groq_api_key else "not_configured"


async def _provider_status_deep() -> tuple[str, str | None, Exception | None]:
    """Perform a minimal REAL reachability probe against the configured provider.

    Only called when ?deep=1 is explicitly requested.  Uses the Groq models/list
    endpoint (a GET with no tokens consumed) as a lightweight connectivity check.

    Returns:
        ("ok", None, None)               — provider is reachable.
        ("unreachable", safe_reason, exc) — unreachable/invalid key; safe_reason is
                                             response-safe, exc is for logging only.
    """
    settings = get_settings()
    if not settings.groq_api_key:
        return "not_configured", None, None

    try:
        # groq.AsyncGroq.models.list() is a cheap GET with no token cost.
        from groq import AsyncGroq

        client = AsyncGroq(api_key=settings.groq_api_key)
        await asyncio.wait_for(client.models.list(), timeout=5.0)
        return "ok", None, None
    except Exception as exc:  # noqa: BLE001
        return "unreachable", _safe_reason(exc, kind="provider"), exc


# ---------------------------------------------------------------------------
# /health endpoint
# ---------------------------------------------------------------------------


@router.get("/health")
async def health(
    deep: bool = Query(default=False, description="Run real provider reachability probe"),
) -> JSONResponse:
    """Health check.

    Default (no ?deep=1): verifies DB reachability only; provider is reported
    based on credential presence (no network call).

    With ?deep=1: also performs a live provider reachability probe.
    """
    settings = get_settings()
    db_status, db_safe_reason, db_exc = await _ping_db()

    # Determine which DB backend is active for the response body
    db_backend = "postgres" if settings.supabase_database_url else "sqlite"

    body: dict[str, Any] = {
        "status": "ok" if db_status == "ok" else "unhealthy",
        "db": db_status,
        "db_backend": db_backend,
    }

    if db_exc is not None:
        body["detail"] = db_safe_reason  # fixed code only — full exception logged, not returned
        log.error(
            "health.db_unreachable",
            db_backend=db_backend,
            reason=db_safe_reason,
            error=str(db_exc),
            exc_type=type(db_exc).__name__,
            **getattr(db_exc, "ping_diag", {}),
            exc_info=True,
        )

    # Provider check — deep probe only when explicitly requested
    if deep:
        prov_status, prov_safe_reason, prov_exc = await _provider_status_deep()
        body["provider"] = prov_status
        if prov_exc is not None:
            body["provider_detail"] = prov_safe_reason
            log.warning(
                "health.provider_unreachable",
                provider="groq",
                reason=prov_safe_reason,
                error=str(prov_exc),
            )
    else:
        body["provider"] = _provider_status_shallow()

    http_status = status.HTTP_200_OK if db_status == "ok" else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=body, status_code=http_status)


# ---------------------------------------------------------------------------
# /version endpoint
# ---------------------------------------------------------------------------

# The deploy workflow tags every image `<repo>:sha-<40-hex git SHA>` and cloudbuild.yaml passes
# that tag into the image as APP_IMAGE_TAG. Only the full-SHA form is trusted: anything else
# (local run, manual build, a renamed tag) reports "unknown", which the scheduled freshness
# check (scripts/check_live_freshness.py) counts as a failure rather than a pass.
_IMAGE_TAG_SHA = re.compile(r":sha-([0-9a-f]{40})$")


def build_sha(image_tag: str | None) -> str:
    match = _IMAGE_TAG_SHA.search((image_tag or "").strip())
    return match.group(1) if match else "unknown"


@router.get("/version")
async def version() -> dict[str, str]:
    """The git commit this running image was built from, or "unknown". No DB or network call."""
    return {"sha": build_sha(os.environ.get("APP_IMAGE_TAG"))}
