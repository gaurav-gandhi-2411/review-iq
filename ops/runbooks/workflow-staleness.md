# Workflow staleness check (missed scheduled runs)

GitHub starts this repo's scheduled workflows 3.5 to 6.5 hours late (measured 2026-12-18/19)
and has been seen to skip runs. GG accepted the lateness (S38). A skipped run raises no alert of
its own: the schedule-failure-alert action fires only when a workflow runs and fails. This check
looks from outside GitHub Actions and alerts when a critical workflow's newest SUCCESSFUL run on
`main` is older than its threshold.

| Workflow file | Label | Threshold |
| --- | --- | --- |
| `db-backup.yml` | db-backup | 30h |
| `db-restore-test.yml` | db-restore-test | 8 days |
| `schema-drift-check.yml` | schema-drift | 30h |
| `migration-drift-check.yml` | migration-drift | 30h |
| `live-freshness.yml` | deploy-freshness | 30h |
| `alert-path-canary.yml` | alert-canary | 30h |

The thresholds live in `WATCHED` in `scripts/check_workflow_staleness.py`. A daily job that is
6.5h late can leave about 27h between successes, so 30h means at least one missed day.

## Pieces (project `reviewiq-prod-260813`, region `asia-south1`)

| Piece | Name | Notes |
| --- | --- | --- |
| Cloud Run Job | `workflow-staleness` | Runs the pinned `keep-failover-probe` image (python 3.11). The script is passed base64 in `CHECK_SRC_B64`. SA `workflow-staleness@` has no roles and no secrets |
| GitHub API | public, unauthenticated | `GET /repos/.../actions/workflows/<file>/runs?status=success&branch=main&per_page=1`, 6 requests per run. The limit is 60/hour per egress IP, shared with other tenants of the Cloud Run egress IPs |
| Log metric | `workflow_staleness_alerts` | `jsonPayload.event` is `workflow_stale` or `staleness_check_error` (label `workflow`), or a scheduler error |
| Alert policy | `Critical workflow missed its schedule` | Sum over 4h > 0, one incident per `workflow`, sent to the existing email channel. 4h is longer than the 3h cadence, so one incident stays open while a workflow is stale and closes about 4h after it recovers |
| Log metric | `workflow_staleness_heartbeat` | `staleness_check_complete`: the check ran to the end |
| Alert policy | `Workflow staleness check silent` | No heartbeat for 13h. The apply script enables it only when the scheduler exists |
| Scheduler | `workflow-staleness-3h` (`7 */3 * * *`) | **Created only with `CREATE_SCHEDULER=1`.** The free tier is 3 jobs per billing account, and this project already has 4, so this one costs $0.10/month: GG's decision |

Everything is created or updated idempotently by `ops/probes/apply-workflow-staleness.sh`.
Re-run it whenever the script changes.

## Log events

`workflow_fresh` INFO · `workflow_stale` ERROR · `staleness_check_error` ERROR (fail closed: API
error, unexpected response, crash) · `staleness_rate_limited` WARNING (stops early, no heartbeat,
exit 0; a check that never completes trips the heartbeat alert rather than paging on each
throttled run) · `staleness_check_complete` INFO (heartbeat). Exit 1 on any stale or error.

## Run and inspect

```bash
# where `<owner-account>` is the project's sole GCP owner identity (substitute at run time)
A=--account=<owner-account>; P=--project=reviewiq-prod-260813
gcloud run jobs execute workflow-staleness $A $P --region=asia-south1 --wait
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="workflow-staleness" AND jsonPayload.event:*' $A $P --freshness=1d --order=asc --format='value(severity,jsonPayload.message)'
```

When an incident fires for a workflow, check its Actions page. If the run was skipped, dispatch it
by hand (`gh workflow run <file> --ref main`). The incident closes about 4h after a check sees a
fresh success.

## Forced-stale drill

```bash
gcloud run jobs execute workflow-staleness $A $P --region=asia-south1 \
  --update-env-vars=STALENESS_THRESHOLD_OVERRIDES=db-backup.yml=0.01 --wait
```

The override applies to that one execution only. Expected: a `workflow_stale` ERROR for
db-backup with `threshold_overridden: true`, and a `Critical workflow missed its schedule`
incident labelled `workflow=db-backup` within a few minutes. Restore: run once without the
override; db-backup logs `workflow_fresh`, and the incident closes when the forced point leaves
the 4h window.

Drill on 2026-12-19, VERIFIED:

- First, with a 300s window: forced run `workflow-staleness-4s42b` at 13:54Z. Incidents for
  db-backup and deploy-freshness opened at 13:58:05Z.
- Both closed at 14:03:05Z. Log metrics write 0 once the window passes, so with a 3h cadence each
  stale run would send a new email.
- The window was widened to 4h because of that.
- With the 4h window: forced run `workflow-staleness-2rt8r` at 14:10Z, incidents open at
  14:11:25Z. Restore run `workflow-staleness-j97b4` at 14:14Z logged db-backup fresh.

## Known gaps

- `live-freshness.yml` has never succeeded on main. It fails until the API serves `/version`
  (#705), so deploy-freshness alerts as stale until then. That is true: deploy freshness has
  not been proven.
- `db-restore-test` runs weekly and was seen starting 12h late (2026-12-14). Its 8-day threshold
  leaves about 24h of margin over a 7-day gap, so one week with more than 24h of lateness alerts
  without a missed run.
- Without the scheduler the check runs only by hand, and the heartbeat policy stays disabled.
- The unauthenticated limit is per egress IP and shared. A noisy neighbour can rate-limit runs.
  That is logged as WARNING, and only persistent throttling (13h without a heartbeat) alerts.
