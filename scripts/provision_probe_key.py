"""Create the synthetic-probe org and one API key, storing the key ONLY in Secret Manager.

Run by GG in his own terminal (S38 decision 5). The admin service's HTTP Basic password lives only in
GG's password manager (ops/runbooks/secret-rotation.md), so no automated session can run this.

What it does, in order:
  1. Prompts for the admin password (getpass: no echo, never in argv, env or a file).
  2. POST /admin/organizations  {name: synthetic-probe, slug: synthetic-probe, plan: free}
     on the IAM-gated admin service, with GG's own gcloud identity token in
     X-Serverless-Authorization (the Authorization header carries the Basic credentials).
     Pass --org-id to reuse an org a previous run created.
  3. With --set-retained only: UPDATE that one org to retention_mode='retained', retention_days=30.
     CSV ingest refuses stateless orgs (app/api/v2/ingest.py) and no endpoint sets the mode, so this
     is a direct production write, scoped by id AND slug. 30 days means the retention sweep deletes
     the probe's synthetic rows by itself. The DB URL is read from Secret Manager into memory.
  4. POST /admin/organizations/{id}/keys {name: probe, quota: 50}.
  5. Pipes the raw key on stdin into `gcloud secrets create probe-api-key --data-file=-` (or
     `versions add` when the secret exists). The key is never printed, logged or written to disk.

Prints only the org id, the key id and the secret version. Every gcloud call passes --account.

    uv run --no-project --isolated --with psycopg2-binary python scripts/provision_probe_key.py --set-retained
"""

from __future__ import annotations

import argparse
import getpass
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from base64 import b64encode
from collections.abc import Callable

ACCOUNT = "gaurav.gandhi1129@gmail.com"
PROJECT = "reviewiq-prod-260813"
ADMIN_URL = "https://review-iq-admin-vd6nfefddq-el.a.run.app"
ORG_SLUG = "synthetic-probe"
SECRET = "probe-api-key"
DB_URL_SECRET = "review-iq-admin-database-url"
KEY_QUOTA = 50

Runner = Callable[[list[str], "str | None"], tuple[int, str]]
Http = Callable[[str, str, dict[str, str], "bytes | None"], tuple[int, bytes]]


def run_cmd(argv: list[str], stdin: str | None = None) -> tuple[int, str]:
    resolved = [shutil.which(argv[0]) or argv[0], *argv[1:]]  # gcloud is gcloud.cmd on Windows
    proc = subprocess.run(  # noqa: S603 - argv is a fixed list, never a shell string
        resolved, input=stdin, capture_output=True, text=True, check=False
    )
    return proc.returncode, proc.stdout + proc.stderr


def gcloud(*args: str) -> list[str]:
    return ["gcloud", *args, f"--account={ACCOUNT}", f"--project={PROJECT}"]


def http(method: str, url: str, headers: dict[str, str], body: bytes | None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https URL
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


class ProvisionError(Exception):
    """Stops the run. Messages never include a secret or a raw response body."""


def admin_headers(password: str, id_token: str) -> dict[str, str]:
    basic = b64encode(f"admin:{password}".encode()).decode()
    return {
        "Authorization": f"Basic {basic}",
        "X-Serverless-Authorization": f"Bearer {id_token}",
        "Content-Type": "application/json",
    }


def identity_token(runner: Runner) -> str:
    code, out = runner(["gcloud", "auth", "print-identity-token", f"--account={ACCOUNT}"], None)
    token = out.strip().splitlines()[-1] if out.strip() else ""
    if code != 0 or not token:
        raise ProvisionError("could not get a gcloud identity token (output withheld)")
    return token


def create_org(headers: dict[str, str], post: Http) -> str:
    body = json.dumps({"name": ORG_SLUG, "slug": ORG_SLUG, "plan": "free"}).encode()
    status, raw = post("POST", f"{ADMIN_URL}/admin/organizations", headers, body)
    if status == 409:
        raise ProvisionError(f"org '{ORG_SLUG}' already exists: re-run with --org-id <its id>")
    if status != 201:
        raise ProvisionError(f"create org failed: HTTP {status}")
    return str(json.loads(raw)["id"])


def set_retained(org_id: str, runner: Runner) -> None:
    import psycopg2  # only needed for this step

    code, db_url = runner(
        gcloud("secrets", "versions", "access", "latest", f"--secret={DB_URL_SECRET}"), None
    )
    if code != 0:
        raise ProvisionError(
            "could not read the admin DB URL from Secret Manager (output withheld)"
        )
    conn = psycopg2.connect(db_url.strip())
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE public.organizations SET retention_mode = 'retained', retention_days = 30 "
                "WHERE id = %s AND slug = %s",
                (org_id, ORG_SLUG),
            )
            if cur.rowcount != 1:
                raise ProvisionError(f"expected to update 1 org, updated {cur.rowcount}")
    finally:
        conn.close()


def create_key(org_id: str, headers: dict[str, str], post: Http) -> tuple[str, str]:
    body = json.dumps({"name": "probe", "quota": KEY_QUOTA}).encode()
    status, raw = post("POST", f"{ADMIN_URL}/admin/organizations/{org_id}/keys", headers, body)
    if status != 201:
        raise ProvisionError(f"create key failed: HTTP {status}")
    data = json.loads(raw)
    return str(data["id"]), str(data["raw_key"])


def store_key(raw_key: str, runner: Runner) -> str:
    code, _ = runner(gcloud("secrets", "describe", SECRET), None)
    if code == 0:
        argv = gcloud("secrets", "versions", "add", SECRET, "--data-file=-")
    else:
        argv = gcloud(
            "secrets", "create", SECRET, "--replication-policy=automatic", "--data-file=-"
        )
    code, out = runner(argv, raw_key)
    if code != 0:
        raise ProvisionError(f"storing {SECRET} failed (gcloud output withheld)")
    return "new secret" if "create" in argv else "new version"


def provision(
    password: str,
    org_id: str | None,
    retained: bool,
    runner: Runner = run_cmd,
    post: Http = http,
) -> dict[str, str]:
    headers = admin_headers(password, identity_token(runner))
    org = org_id or create_org(headers, post)
    if retained:
        set_retained(org, runner)
    key_id, raw_key = create_key(org, headers, post)
    stored = store_key(raw_key, runner)
    return {"org_id": org, "key_id": key_id, "secret": f"{SECRET} ({stored})"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--org-id", help="reuse an existing synthetic-probe org")
    parser.add_argument(
        "--set-retained", action="store_true", help="switch the org to retained/30d"
    )
    args = parser.parse_args(argv)
    password = getpass.getpass("Admin password (not echoed): ")
    try:
        result = provision(password, args.org_id, args.set_retained)
    except ProvisionError as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    for k, v in result.items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
