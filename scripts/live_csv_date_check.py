"""Live check: upload a CSV with mixed date formats as the synthetic-probe org, compare stored dates.

S38 decision 5 (follow-up to S37's python-dateutil 4.0.0 check, which could not exercise the live
ingest path). Expected dates come from this checkout's own app.core.csv_ingest (detect the file-wide
day/month convention, then parse each value), exactly as POST /v2/ingest/csv does; the live values
are read back from GET /v2/reviews after the job finishes. Any difference fails.

The probe key is read from Secret Manager (probe-api-key, created by scripts/provision_probe_key.py)
into memory and sent only in the X-API-Key header. It is never printed, logged or written.
Cost: one ingest job of len(ROWS) rows on the probe org (quota 50), extracted by the normal pipeline.

    uv run python scripts/live_csv_date_check.py
"""

from __future__ import annotations

import csv
import io
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.csv_ingest import detect_dayfirst_convention, parse_review_date  # noqa: E402

ACCOUNT = "gaurav.gandhi1129@gmail.com"
PROJECT = "reviewiq-prod-260813"
API = "https://api.samidhareviews.xyz"

# One column, mixed shapes. "13/03/2026" makes the file day-first, so "04/03/2026" is 4 March.
DATES = [
    "2026-03-01",
    "2026-03-02T10:30:00Z",
    "13/03/2026",
    "04/03/2026",
    "5 Mar 2026",
    "March 6, 2026",
    "2026/03/07",
    "08-03-2026",
    "not a date",
    "",
]


def probe_key() -> str:
    gcloud = shutil.which("gcloud") or "gcloud"
    proc = subprocess.run(  # noqa: S603 - fixed argv
        [
            gcloud,
            "secrets",
            "versions",
            "access",
            "latest",
            "--secret=probe-api-key",
            f"--account={ACCOUNT}",
            f"--project={PROJECT}",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        sys.exit("FAILED: could not read probe-api-key from Secret Manager (output withheld)")
    return proc.stdout.strip()


def call(
    method: str, path: str, key: str, body: bytes | None = None, ctype: str | None = None
) -> dict:
    headers = {"X-API-Key": key, "User-Agent": "review-iq-live-csv-date-check"}
    if ctype:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(f"{API}{path}", data=body, method=method, headers=headers)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https URL
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        sys.exit(f"FAILED: {method} {path} -> HTTP {exc.code}: {exc.read()[:300]!r}")


def expected(rows: list[dict[str, str]]) -> dict[str, str | None]:
    raw = [r["date"] for r in rows if r["date"].strip()]
    dayfirst = detect_dayfirst_convention(raw)
    out: dict[str, str | None] = {}
    for r in rows:
        parsed = parse_review_date(r["date"], dayfirst) if r["date"].strip() else None
        if parsed is not None and parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)  # stored as timestamptz; naive means UTC
        out[r["text"]] = parsed.astimezone(UTC).isoformat() if parsed else None
    return out


def main() -> int:
    run = uuid.uuid4().hex[:8]
    product = f"s38-date-probe-{run}"
    rows = [
        {
            "text": f"Synthetic probe review {i} ({run}): the charger works fine.",
            "product": product,
            "date": d,
        }
        for i, d in enumerate(DATES)
    ]
    want = expected(rows)
    if "--dry-run" in sys.argv:
        for r in rows:
            print(f"{r['date']!r:24} expected={want[r['text']]}")
        return 0

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["text", "product", "date"])
    writer.writeheader()
    writer.writerows(rows)
    boundary = f"----s38{run}"
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="probe.csv"\r\n'
        f"Content-Type: text/csv\r\n\r\n{buf.getvalue()}\r\n--{boundary}--\r\n"
    ).encode()

    key = probe_key()
    job = call("POST", "/v2/ingest/csv", key, body, f"multipart/form-data; boundary={boundary}")
    print(
        f"job {job['job_id']}: total={job['total']} date_column={job.get('date_column')} "
        f"date_ambiguous={job.get('date_ambiguous')}"
    )
    deadline = time.time() + 900
    while True:
        st = call("GET", f"/v2/ingest/{job['job_id']}", key)
        if st["status"] in ("done", "failed") or time.time() > deadline:
            break
        time.sleep(15)
    print(f"job status={st['status']} processed={st.get('processed')} failed={st.get('failed')}")

    got_rows = call("GET", f"/v2/reviews?product={product}&limit=50", key).get("results", [])
    got = {r.get("review_text"): r.get("review_date") for r in got_rows}
    diffs = 0
    for r in rows:
        w = want[r["text"]]
        g = got.get(r["text"], "<missing>")
        g_norm = (
            datetime.fromisoformat(g).astimezone(UTC).isoformat() if g and g != "<missing>" else g
        )
        ok = g_norm == w
        diffs += 0 if ok else 1
        print(f"[{'ok' if ok else 'DIFF'}] {r['date']!r:24} expected={w} live={g_norm}")
    print(f"LIVE CSV DATE CHECK: {len(rows) - diffs}/{len(rows)} match")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
