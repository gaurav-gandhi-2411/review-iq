# Workflow staleness check (missed scheduled runs)

GitHub starts this repo's scheduled workflows 3.5 to 6.5 hours late (measured 2026-12-18/19)
and has been seen to skip runs. GG accepted the lateness (S38). A skipped run raises no alert of
its own: the schedule-failure-alert action fires only when a workflow runs and fails. This check
looks from outside GitHub Actions and alerts when a critical workflow's newest SUCCESSFUL run on
`main` is older than its threshold.

| Workflow file | Label | Threshold |
| --- | --- | --- |
| `db-backup.yml` | db-backup | 30h |
| `db-restore-test.yml` | db-restore-test | 9 days |
| `schema-drift-check.yml` | schema-drift | 30h |
| `migration-drift-check.yml` | migration-drift | 30h |
| `live-freshness.yml` | deploy-freshness | 30h |
| `alert-path-canary.yml` | alert-canary | 30h |

The thresholds live in `WATCHED` in `scripts/check_workflow_staleness.py`.

## How it runs (no new scheduler, $0)

```
Cloud Scheduler failover-probe-nightly (02:30 UTC, existing)
  -> Cloud Run Job failover-probe: scripts/run_probe_then_start_job.py
       1. runs the failover probe; its exit code is the job's exit code
       2. ALWAYS starts Cloud Run Job workflow-staleness (even if the probe failed or crashed)
  -> Cloud Run Job workflow-staleness: scripts/check_workflow_staleness.py (own execution and logs)
```

A new Cloud Scheduler job would cost $0.10/month: the free tier is 3 jobs per billing account and
this project already has 4. So the existing failover-probe trigger starts the check instead.

| Piece | Name | Notes |
| --- | --- | --- |
| Cloud Run Job | `workflow-staleness` | Runs the pinned `keep-failover-probe` image (python 3.11). The script is passed base64 in `CHECK_SRC_B64`. SA `workflow-staleness@` has no roles and no secrets |
| IAM | `run.invoker` on this job only | For the existing `failover-probe@` SA, its starter |
| GitHub API | public, unauthenticated | `GET /repos/.../actions/workflows/<file>/runs?status=success&branch=main&per_page=1`, 6 requests per run. The limit is 60/hour per egress IP, shared with other tenants |
| Log metric | `workflow_staleness_alerts` | `workflow_stale` or `staleness_check_error`, label `workflow` |
| Alert policy | `Critical workflow missed its schedule` | Sum over 25h > 0, one incident per workflow, existing email channel |
| Log metric | `workflow_staleness_heartbeat` | `staleness_check_complete` |
| Alert policy | `Workflow staleness check silent` | Absence over a 25h summing window, plus 5h, fires 30h after the last heartbeat |

Both setup scripts are idempotent. Run `ops/probes/apply-workflow-staleness.sh` first (job,
binding, metrics, policies), then `ops/probes/apply-failover-probe.sh` (the wrapper). Pass
`PROBE_IMAGE=<current image>` to keep the probe on its current image. Re-run them whenever either
script changes.

### Why these windows (Cloud Monitoring limits)

- Alert windows are capped at 25h ("Alignment periods longer than 25h are not supported").
  Absence durations are capped at 23h30m.
- **Stale alert, 25h:** the trigger fires every 24h, so a workflow that stays stale is re-logged
  inside the window. One incident stays open until it recovers, then closes about 25h later.
  With a 300s window each incident closed within 5 minutes, which would mean a new email every
  run (measured 2026-12-19).
- **Heartbeat, 25h window + 5h absence = 30h:** the metric writes no zeros between runs. A
  threshold "count < 1" therefore sees no data and never fires, so the alert must be an
  absence condition.
  - A plain 23.5h absence would fire every night just before the next run.
  - With a 25h summing window, each heartbeat keeps the summed series present for 25h. The
    absence condition then waits 5h more.

## Log events

| Event | Severity | Meaning |
| --- | --- | --- |
| `workflow_fresh` | INFO | Within threshold |
| `workflow_stale` | ERROR | Last success on `main` is older than the threshold |
| `staleness_check_error` | ERROR | Fail closed: API error, unexpected response, or crash |
| `staleness_rate_limited` | WARNING | Stops early with no heartbeat and exit 0. Only persistent throttling alerts, through the heartbeat |
| `staleness_check_complete` | INFO | Heartbeat |

In the failover-probe job:
- `chained_job_started` (INFO) and `chained_job_start_failed` (WARNING) report the start.
- A failed start is a WARNING, never an ERROR, so it doesn't fire the failover alert. The
  heartbeat alert covers it.

## Run and inspect

```bash
# where `<owner-account>` is the project's sole GCP owner identity (substitute at run time)
A=--account=<owner-account>; P=--project=reviewiq-prod-260813
gcloud run jobs execute workflow-staleness $A $P --region=asia-south1 --wait
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="workflow-staleness" AND jsonPayload.event:*' $A $P --freshness=1d --order=asc --format='value(severity,jsonPayload.message)'
gcloud logging read 'resource.labels.job_name="failover-probe" AND jsonPayload.event:*' $A $P --freshness=1d --format='value(severity,jsonPayload.message)'
```

When an incident fires for a workflow, check its Actions page. If the run was skipped, dispatch it
by hand (`gh workflow run <file> --ref main`).

## Forced-stale drill

```bash
gcloud run jobs execute workflow-staleness $A $P --region=asia-south1 \
  --update-env-vars=STALENESS_THRESHOLD_OVERRIDES=db-backup.yml=0.01 --wait
```

The override applies to that one execution only. Expected: a `workflow_stale` ERROR for db-backup
with `threshold_overridden: true`, and an incident labelled `workflow=db-backup` within a few
minutes.

Drill on 2026-12-19, VERIFIED:
- The forced runs opened per-workflow incidents within 1–4 minutes.
- The restore runs logged db-backup fresh.
- With the 4h window used then, the forced db-backup incident closed by itself 4h later
  (14:11:25Z to 18:13:58Z).

## Known gaps

- `live-freshness.yml` has never succeeded on main: it fails until the API serves `/version`
  (#705). Until then, deploy-freshness holds one open stale incident. That is true: deploy
  freshness has not been proven.
- The unauthenticated limit is per egress IP and shared. A noisy neighbour can rate-limit a run.
  That is logged as WARNING; with one run a day, a single throttled night shows up as a missing
  heartbeat about 30h later.
- If the failover-probe job itself never starts (scheduler or job broken), both checks are
  silent. The failover probe has the same gap today (`failover-probe.md`, Known gaps). The
  staleness heartbeat alert is what catches it.
