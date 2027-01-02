"""Record real Judge.me list responses into a replayable, redacted fixture (spec section 9).

READ-ONLY and MANUAL: run by GG against a test store, never in CI. Token and shop come from the
environment (JUDGEME_API_TOKEN, JUDGEME_SHOP_DOMAIN); the token is never printed and never
written. Reviewer PII (the whole ``reviewer`` object, plus any email/phone-looking string value)
is redacted BEFORE the file is written, so the fixture is safe to commit after a read-through.

    $env:JUDGEME_API_TOKEN="..."; $env:JUDGEME_SHOP_DOMAIN="x.myshopify.com"
    python scripts/record_judgeme_fixture.py --pages 4 --per-page 100 --out tests/fixtures/judgeme/recorded_day1.json

Preferred since S36: keep the token out of every terminal and chat. Store it in Secret Manager (Console) as
``judgeme-test-token``; ``--secret judgeme-test-token`` reads it into memory through gcloud (output captured,
never printed). The shop domain is not secret and goes on the command line:

    python scripts/record_judgeme_fixture.py --secret judgeme-test-token --shop x.myshopify.com \
        --out tests/fixtures/judgeme/recorded_day1.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
from app.core.ingestion.judgeme_client import JUDGEME_BASE_URL, validate_shop_domain

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")
# S31: Judge.me's OpenAPI (judge.me/api/docs.yaml) puts the reviewer's IP on the REVIEW as `ip_address` (and `ip_addr`
# on create), outside the `reviewer` object, so dropping `reviewer` alone would commit a real IP to the public repo.
_PII_KEYS = {"reviewer", "email", "phone", "ip_address", "ip_addr"}
_IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def redact(value: Any) -> Any:
    """Recursively drop reviewer identity; mask email/phone-shaped strings anywhere."""
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if k in _PII_KEYS else redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _IPV4.sub("[IP]", _PHONE.sub("[PHONE]", _EMAIL.sub("[EMAIL]", value)))
    return value


async def record(shop: str, token: str, pages: int, per_page: int) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as http:
        for page in range(1, pages + 1):
            resp = await http.get(
                f"{JUDGEME_BASE_URL}/reviews",
                headers={"X-Api-Token": token},
                params={"shop_domain": shop, "per_page": per_page, "page": page},
            )
            try:
                body: Any = resp.json()
            except ValueError:
                body = {"_non_json_body": resp.text[:200]}
            keep = {k: v for k, v in resp.headers.items() if k.lower() in {"retry-after"}}
            entries.append(
                {
                    "page": page,
                    "per_page": per_page,
                    "status": resp.status_code,
                    "headers": keep,
                    "body": redact(body),
                }
            )
            if resp.status_code != 200 or not isinstance(body, dict) or not body.get("reviews"):
                break
    return {"shop_domain": "REDACTED", "requests": entries}


GCP_PROJECT = "reviewiq-prod-260813"
GCP_ACCOUNT = "gaurav.gandhi1129@gmail.com"


def token_from_secret(name: str) -> str:
    """Read the latest version of a Secret Manager secret into memory. Never printed; a failure reports
    gcloud's exit code only, because its stderr could echo request details."""
    cmd = [
        "gcloud", "secrets", "versions", "access", "latest", f"--secret={name}",
        f"--project={GCP_PROJECT}", f"--account={GCP_ACCOUNT}",
    ]  # fmt: skip
    r = subprocess.run(
        cmd, capture_output=True, text=True, shell=sys.platform == "win32", check=False
    )
    if r.returncode != 0:
        raise RuntimeError(f"could not read secret {name!r} (gcloud exit {r.returncode})")
    return r.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=4)
    ap.add_argument("--per-page", type=int, default=100)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--secret", help="Secret Manager secret holding the private token")
    ap.add_argument("--shop", help="shop domain, e.g. x.myshopify.com (not secret)")
    args = ap.parse_args()
    token = (
        token_from_secret(args.secret) if args.secret else os.environ.get("JUDGEME_API_TOKEN", "")
    )
    shop = args.shop or os.environ.get("JUDGEME_SHOP_DOMAIN", "")
    if not token or not shop:
        print(
            "Give --secret and --shop (or set JUDGEME_API_TOKEN and JUDGEME_SHOP_DOMAIN).",
            file=sys.stderr,
        )
        return 2
    data = asyncio.run(record(validate_shop_domain(shop), token, args.pages, args.per_page))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {args.out} ({len(data['requests'])} pages)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
