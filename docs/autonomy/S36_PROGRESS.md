# S36 progress (six weeks after S35; 2026-12-17 IST = 2026-12-16 UTC evening)

Standing rules: `docs/specs/s31-autonomous-run.md` sections 1, 2, 3, 4, 5 and 9; project `CLAUDE.md` (no-cd rule). No paid spend.
VERIFIED = observed this session with a command or artifact; BELIEVED = inferred or stated elsewhere. All gcloud calls used
`--account=gaurav.gandhi1129@gmail.com`. Times are UTC unless marked IST.

## Current task

Done: audit, the urgent fixes (PRs open), the next-steps plan. See the queue and the handoff summary in `docs/STATUS.md`.

## 1. Audit (read-only)

### 1a Production, 2026-11-02 19:00 to 2026-12-16 20:00 UTC (VERIFIED)

| Check | Result |
|---|---|
| `/health` now | 200 x3, 0.40-0.45 s, `{"status":"ok","db":"ok"}` |
| Deploys since 11-02 | none after S35's: `review-iq-00111-kfc` (11-03 07:59) serves 100 percent; `00110-6zb` tagged `smoketest`. Admin `00092-wh5` (11-03). Classify `00002-zh5` (10-22). The 11-03 merges #590, #588, #644 did not deploy (no app path) |
| `llm.rate_limited` / `llm.failover` | 0 / 0 |
| `db_timeout` | 1: 2026-12-12 23:45:22, `/health` 503 after 8.0 s, `health.db_unreachable` stage `connect` (the known Sydney-pooler connect cost, #499) |
| ERROR entries | 82 project-wide: 80 are one external scan on 2026-12-11 07:03-07:04 (one IPv6, desktop UA) hitting `/internal/retention/purge` and `/webhooks/google/reviews`, which return 503 by design when unconfigured (`retention_trigger.not_configured`, `google_webhook.no_push_token_configured`); in the same 2 h it also got 401/422/429 elsewhere and ingest-tick rejected 3 bad tokens. 1 is the 12-12 health 503. 1 is a Scheduler ingest-tick attempt 2026-12-09 04:52 (INTERNAL); the next ticks succeeded |
| Cloud Monitoring | 16 violation openings, all auto-resolved: "Uptime failure rate" 13 (11-24, 11-25, 11-30 x2, 12-01, 12-02, 12-10 x4, 12-12, 12-16) and "Uptime failure" (availability) 3 (all 11-30). Cause: the checker's failed probes were HTTP 500 at about 7 s from **Firebase Hosting** (`api.samidhareviews.xyz` is a CNAME to `reviewiq-prod-260813.web.app`, ADR 0009), plus REQUEST_EXCEPTION / HOST_UNREACHABLE from single regions. In the 11-30 15:48-15:56 window Cloud Run logged 41/41 `/health` 200 and none over 5 s, so the failing layer is the hosting edge, not the app (BELIEVED mechanism; Firebase-side logs not available). 12-10 was 28 failures from apac-singapore alone |
| failover-probe-nightly | ENABLED; last 50 executions all succeeded (latest 12-16 02:30) |
| Schedulers | ingest-tick ENABLED (last 12-16 20:00); failover-probe ENABLED; digest-daily and detector-sweep PAUSED (unchanged) |
| Classify service | one binding, `roles/run.invoker` -> `review-iq-runner@`; unauthenticated POST 403 |
| Model env | `SECONDARY_PROVIDER_MODEL=openai/gpt-oss-120b`, kind groq; primary models are code defaults (`gpt-oss-120b` large, `gpt-oss-20b` small) |

### 1b Models (VERIFIED)

- Groq `GET /openai/v1/models` with each key (read from Secret Manager in-process, never printed): **both orgs serve `openai/gpt-oss-120b`
  and `openai/gpt-oss-20b`, `active=True`**, 11 models each.
- Groq's deprecations page (fetched 2026-12-16): no gpt-oss entry; the latest entries are `groq/compound(-mini)` (shut 2026-09-21) and
  `qwen/qwen3.6-27b` (shut 2026-09-14). gpt-oss models appear only as recommended replacements.
- The repo's daily "Model Availability Check" workflow: success 12-16.

### 1c Database (VERIFIED)

- Supabase active: `/health` reports `db: ok`, ingest-tick runs every 2 min.
- "DB Backup" workflow: success 12-16. "DB Restore Test": success 12-14. Migration and Schema Drift checks: success 12-16.

### 1d Costs

- Cloud Build: 3 builds since 11-02 (11-02, 11-03 x2), all in S35. Free tier (2,500 min/month) not approached (VERIFIED count).
- Artifact Registry `cloud-run-source-deploy`: 1,450 MB. Cleanup policy ENFORCING (`delete-stale` > 30 days, keep 3 newest, keep
  `keep-*`); no image pushed since 11-03, so nothing aged out of the protected set; 0 delete audit entries (VERIFIED). Above the 0.5 GB
  free tier: about $0.10 a month at $0.10/GB-month (BELIEVED price). `gcf-artifacts` about 452 MB (another location, not inspected).
- Cloud Run: about 9,400 requests a day (uptime check 6 regions x 1/min, ingest-tick 720/day, plus little else), so about 0.28 M a
  month, under the 2 M free requests (BELIEVED arithmetic; CPU-seconds not measured).
- **Billed amount: NOT verified.** The Budget API call failed because gcloud's quota project points at `stylemaitri-prod-260813` (another
  session's setting) where that API is disabled; I did not enable an API in another project. No billing export exists. GG: Console cost view.

### 1e A18 120b secondary (VERIFIED)

- Not scored by 2026-11-15: 45 of 200 rows, unchanged since 11-02. Registered rule applied once (INCOMPLETE, n = 45). See section 2.

### 1f Repo (VERIFIED, 2026-12-16 20:20 UTC)

- Main: last commit `322e4aa` (11-03, GG merged #644, #588, #590). No other actor since. Scheduled workflows on main all green 12-14/12-16.
- **New blocker 1:** the `npm-audit` job fails every PR since 2026-12-07: `cross-spawn` 7.0.6 (GHSA-ghv9-86vm-4v8m critical,
  GHSA-w3gc-668g-rf8f, GHSA-m6qr-m48x-3xhh; published 12-01/12-04) and, since 12-16, `vite` 8.3.5 (GHSA-p4f5-76q4-ffq7 critical).
  Main itself fails the gate (local `python scripts/npm_audit_gate.py` exit 1); it just has not had a push.
- **New blocker 2:** the REQUIRED `bypassrls-check` failed three times in ten minutes on 12-16 with Docker Hub's anonymous-pull 429.
- **The braces advisory GHSA-vfj7-8cjw-p6xm was WITHDRAWN by GitHub on 2026-10-23** (`gh api advisories/...`: `withdrawn_at`);
  `npm audit` no longer reports braces, so the 12-31 allowlist expiry can never fail the gate.
- Dependabot alerts, code scanning: disabled / no analysis. Secret scanning: 0 open. Repo advisories: 0.
- Open PRs (32 at start): CONFLICTING 1 (#485); BLOCKED 1 (#672, lint-and-test fails); UNSTABLE 2 (#673, #674: npm-audit); new
  Dependabot since S35: #660 (jsdom 31, major, dev), #662 (types-requests), #664 (**python-dateutil 4.0.0**, major; #654's 3.0 was
  superseded), #671 (web minor/patch, 14), #672 (python minor/patch, 14, touches `requirements-classify.*`), #673, #674. The rest
  BEHIND or CLEAN, unchanged since 11-03.

### 1g Local (VERIFIED, report only)

- `C:\Users\gaura\.claude`: on `main`, 0 ahead / 0 behind `origin/main` (`49ee559`, #87); #82 (`34b525e`) is in HEAD, so it is live.
  Uncommitted edits remain: `settings.json`, `scripts/hook_guard_worktree_clone.py`, `scripts/hook_session_disk.py`, the waiver audit
  log, plus untracked daemon/jobs files. Not touched.
- Disk: C: 235.2 GB free at start; D: 1,357 GB free.
- Leftover worktree `review-iq-wt-work` (on merged #644's branch at start) reused for #610 this session.

## 2. Queue

| ID | Task | Status | Evidence |
|---|---|---|---|
| 2a | braces reachability | **moot**: advisory withdrawn 10-23; also dev-only (`dev: true`, tailwind 3 build chain) | `gh api advisories/GHSA-vfj7-8cjw-p6xm` |
| 2c | allowlist fallback | replaced by **#676**: drop the dead entry (extension pointless) | 6/6 tests |
| 2d-1 | npm-audit criticals | **#675**: lockfile-only `npm audit fix`, all 47 changed entries dev; audit 13 -> 0; CSS byte-identical | lint, 73 tests, build |
| 2d-2 | required check vs Docker Hub 429 | **#678**: postgres image from ECR Public | self-tests on its own run |
| 1e | A18 120b secondary | **#677**: scored once, INCOMPLETE n = 45; verifier 14/14 | PR comment |
| 2d-3 | #485 conflict | **resolved**, net diff 5 lines (Gemini wording on main's newer bindings) | pushed |
| 2b | #610 CLEAN + screenshots | **done, not merged**: main merged twice (second time after #660), lockfile regenerated, criticals cleared (`npm audit` 0), lint 0, 70/70 tests, build OK; screenshots re-rendered in CI and committed in `reports/screenshots/s36-tailwind4/`; PR body lists every difference | below |
| 3 | Plan | `docs/plans/s37-next-steps.md` | this PR |

### 2b detail: every visual difference in #610 (pixel diff, 24 pairs, CI runs 49896951867 before / 49896876876 after)

- 360 px dashboard (normal, urgent, error, empty): **identical**. Dark = light in every pair.
- 1280 px dashboard: (1) the range selector's chips and border box are about 3 px taller, and everything below moves down 3 px (error
  and empty states: a pure 3 px shift, 0 residual); (2) normal and urgent states: the urgent card's heading block is about 5-6 px
  taller, so its rows sit lower; page height +9 px (2720 -> 2729); text, colours and borders unchanged.
- Login (both widths): (3) the autofocused "Work email" input shows a dark outline around its green focus ring (0.14 / 0.43 percent
  of pixels). The only difference a user would plausibly notice.
- /try (both widths): (4) the header's bottom shadow/border renders differently (rows 57-60, full width, 0.44 percent).
- Not covered: session-gated pages (no fixture preview).

## Incidents and concurrent activity

- **#660 (jsdom 30 -> 31, a major, dev-only) was merged to main at 2026-12-16 20:26 UTC by the `gaurav-gandhi-2411` account, not by
  this session** (this session merged nothing). It made #610 conflict on the lockfile (resolved) and put #675-#678 BEHIND (updated).
  BELIEVED: GG, or another session using GG's gh credentials.
- The GitHub API rate limit for the account ran out twice (20:35, 20:38 UTC) with this session having made a few hundred calls; another
  consumer on the same account is active. Waited for the reset rather than retrying in a loop.

## Merges this session (gate `merge_gate.py` eligible, squash, `--match-head-commit`)

| PR | Merge commit | Notes |
|---|---|---|
| #678 | `d89fe25` | Required `bypassrls-check` passed on ECR Public; its own `npm-audit` failed only because main's lockfile had the criticals (not a required check) |
| #675 | `e0bcfd6` | All 7 checks green. After merge: `app.samidhareviews.xyz` `/` and `/try` 200, API `/health` 200 (Vercel redeploy of the web app; BELIEVED complete, not inspected in Vercel). Main CI at `e0bcfd6`: success (at `d89fe25` only npm-audit failed, as expected) |
| #676 | `6ac3b5c` | All 7 checks green |
| #677 | `caddb9f` | Verifier 14/14; branch updated after #676 (strict up-to-date), all 7 checks green |

## Decisions log

- (A) Merge order #678 then #675: each blocked the other's checks (#675 needed the image fix for the required check; #678's
  non-required npm-audit needed #675). The gate counts required checks only; #678 was eligible first.

- (A) Braces: no allowlist extension. The advisory is withdrawn; extending a dead entry would be a control that never fires. Removed
  instead (#676), with tests that keep the expiry path covered and fail if braces comes back.
- (A) #675 is lockfile-only `npm audit fix` without `--force`; every changed package is a dev dependency.
- (A) #678 changes only the required check's image. Backup, restore, schema-drift and pre-cutover jobs also pull from Docker Hub; they
  passed on 12-16 and touch the production DB path, so they are a follow-up (plan, maintenance list), not bundled.
- (A) A18 secondary: an input check first (re-ran the scorer without `--llm120`; JSON-equal to main), then exactly one run with
  `--llm120`. An earlier attempt with a wrong `--llm20` path crashed before writing (every 20b row empty -> empty array -> `~` on
  float64); nothing was scored by it. Logged as a process note in the report, not a deviation of the rule.
- (A) uv's trampoline write to `%TEMP%` failed twice (os error -2147024786); used a throwaway venv in scratch (numpy pinned to the
  project's 2.4.4, scikit-learn 1.9.1) layered over the project venv by a `.pth`. Nothing installed into any shared environment.
- (A) Did not update the ~15 BEHIND parked PRs: each update reruns CI on a backlogged runner pool and none changes what GG decides.

## Addendum (GG, after the plan): Docker Hub, Firebase 500s, billing, then GG's decisions

### 1. Remaining Docker Hub pulls: #683, merged `89be2e8`

`db-backup.yml`, `db-restore-test.yml`, `schema-drift-check.yml`, `pre-cutover-verification.yml` now use
`public.ecr.aws/docker/library/postgres:17` (5 lines). Proven before merging by `workflow_dispatch` on the branch (VERIFIED):
DB Backup 49932835312 (ECR digest `sha256:2c8b5bd9…`, dump 64K, integrity checks passed), DB Restore Test 49933422681 (restored
that dump), Schema Drift 49932840480, Pre-Cutover 49932845414; no rate-limit lines in any log. Gate: eligible (no gate-4 path).
Open: confirm the first scheduled backup (18:00 UTC) after the merge. Not covered: `Dockerfile`/`Dockerfile.classify` still use
`python:3.11-slim` from Docker Hub (Cloud Build, not Actions; not seen failing).

### 2. Uptime 500s: the failures never reach Cloud Run

Script-level evidence (Cloud Monitoring `uptime_check/check_passed`, `uptime_checks` result log, Cloud Run request log):
- 36 failure windows from 11-02 to 12-16; most are one checker location (a network blip near the checker); about 10 hit 4-6
  regions at once.
- Reach test, every multi-region window since 11-25 (VERIFIED; Cloud Run request logs keep about 30 days):

  | window (UTC) | expected checks | reached Cloud Run | failures logged | sum |
  |---|---|---|---|---|
  | 11-25 10:30-10:45 | 90 | 84 (all 200) | 8 | 92 |
  | 11-30 15:45-15:57 | 72 | 61 | 12 | 73 |
  | 11-30 17:20-17:32 | 72 | 65 | 9 | 74 |
  | 12-01 12:10-12:20 | 60 | 55 | 5 | 60 |
  | 12-02 09:05-09:20 | 90 | 87 | 3 | 90 |
  | 12-10 14:05-16:30 | 870 | 868 | 28 | 896 |
  | 12-12 11:05-11:15 | 60 | 57 | 6 | 63 |
  | 12-16 17:38-17:46 | 48 | 46 | 3 | 49 |

  Arrivals plus failures equal the checks sent, so the failing checks never reached Cloud Run; Cloud Run answered every request
  in every window with 200 (max 1.4 s; 6.9 s once, during an instance start at 12-16 17:42). The 12-10 exception (sum above
  expected) is the Singapore-only stretch of 10 s timeouts: those requests reached Cloud Run and were answered fast, so the time was
  lost between the edge and the checker.
- Failure kinds since 11-17 (91): 49 REQUEST_EXCEPTION at 10 s, 28 HTTP 500 with a 14-byte body at about 1 s, 8 HOST_UNREACHABLE,
  6 others (500/502/503 singles).
- Firebase status: one Hosting incident since 11-02, "elevated 502 errors on requests for dynamic content", 11-11 19:25 to 11-12
  18:06, overlapping our 11-11 19:23 window (that window predates log retention, so it is not reach-tested).
- Real users: requests that reached Cloud Run in these windows were all 200; a real request that failed at the edge leaves no
  record, because Firebase Hosting's Cloud Logging integration is off. UNKNOWN, not "none".
- Cloud Run domain mapping: not available in asia-south1 (Google's list: asia-east1, asia-northeast1, asia-southeast1,
  europe-north1, europe-west1, europe-west4, us-central1, us-east1, us-east4, us-west1) and Preview, "not recommended for production".

Proposed (free; nothing changed, each needs GG's yes because it touches production config):
1. Turn on Firebase Hosting's Cloud Logging integration, to see edge status codes for real traffic (volume far inside the free
   50 GiB logging allotment).
2. Add a second uptime check straight at the service's `run.app` URL, so an alert says "edge" or "app".
3. Retry idempotent GETs once on 5xx in the web client (a small code change, normal review).
4. Not recommended: a global external Application Load Balancer (the documented production path) costs about $18/month; moving
   the service to a domain-mapping region moves the data path out of India.

### 3. Billing

Billing and Budget APIs were already enabled in the project. Budgets read (`reviewiq-prod-260813-monthly-cap`: 2,500). Actual spend:
NOT VERIFIED, because no project on the billing account exports billing to BigQuery (checked all 15 projects) and no API returns
spend without one. Usage (VERIFIED, Cloud Monitoring, 11-02 to 12-17): `review-iq` 103,958 instance-seconds and 431,043 requests;
`review-iq-classify` 162 s and 766; `review-iq-admin` 25 s and 4. That is inside the Cloud Run free tier, which is shared across
the billing account. Likely charges (BELIEVED): Secret Manager (17 secrets against 6 free versions), Artifact Registry (1.45 GB
against 0.5 GB free). Four scheduler jobs exist (2 paused) against 3 free per billing account.

### GG's decisions, acted on

- **#610:** main merged in again (conflict with #680 in `web/package.json` resolved: `@vitejs/plugin-react` ^6.3.1, autoprefixer
  dropped as in Tailwind 4; lockfile rebuilt; audit 0, lint 0, 70/70, build OK); all checks green, CLEAN at `aac30a4`. The merge
  gate FAILS gate 4 on `web/src/pages/ApiKeys.tsx` (path segment "apikeys"); the change in that file is only
  `focus:outline-none` to `focus:outline-hidden` on two inputs. A failing gate is a human merge (rule 70a; s31 spec 1), so it is
  back in draft. The live smoke test waits for the merge.
- **#660:** closed as GG's merge. Also by GG's account on 12-16 at 22:23-22:39 UTC: #673, #680, #664 (python-dateutil 4.0.0).
- **Judge.me first:** runbook rewritten (`docs/runbooks/judgeme-test-store.md`, re-verified 2026-12-17); seed CSV
  `ops/judgeme/seed-reviews.csv` built by `scripts/build_judgeme_seed_csv.py`; recorder takes `--secret judgeme-test-token`.
  PRs: #684 (seed CSV, builder, runbook; gate-eligible after this record was split out to keep it under 400 lines) and #685
  (recorder `--secret`, 40 tests pass; gate 4 fails on the secret-handling test file, so it is a draft for GG to merge).
  - Free-plan REST API: UNCONFIRMED (App Store free list does not mention it; the API page names no plan; judge.me/pricing returned
    403 to fetching). Free route: a development store gets the Awesome plan free for testing (VERIFIED, help 8278390). CSV import
    is on the Free plan (VERIFIED, help 8415368).
  - Seed: 50 rows from the CC0 Women's E-Commerce Clothing Reviews corpus; ratings 1-5 = 9/9/8/9/15; 12 of the 18 low-star rows
    name an actionable problem. 4,382 corpus rows were dropped by the leakage ledger before sampling; an independent per-body
    re-check gives 0 sealed (of 11,583), 0 ledger and 0 excluded hashes; `leakage_ledger check` passes with the CSV tracked. The
    quarantined held-out Hindi/Hinglish fixtures were NOT used (putting them in a store would expose them), and the Flipkart
    vernacular subset was not used (its rows come from non-CC0 corpora).

## Deviations

None against a registered rule.

## Resources

| Resource | Used |
|---|---|
| Groq | 0 tokens (two `GET /models` metadata calls, one per org) |
| Kaggle | 0 |
| GCP | read-only (logging, run, scheduler, artifacts, IAM read, one classify unauthenticated POST) |
| Disk | see the session report |
