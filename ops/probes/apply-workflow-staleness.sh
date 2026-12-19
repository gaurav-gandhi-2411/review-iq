#!/usr/bin/env bash
# Idempotent create/update of the GCP-hosted check for MISSED critical GitHub workflow runs (S38).
# Same pattern as ops/probes/apply-failover-probe.sh.
#
#   Cloud Scheduler `failover-probe-nightly` (02:30 UTC, the EXISTING trigger)
#     -> Cloud Run Job `failover-probe` runs its probe, then ALWAYS starts:
#       -> Cloud Run Job `workflow-staleness` (SA workflow-staleness: NO roles, NO secrets)
#         -> scripts/check_workflow_staleness.py: unauthenticated GET of the public repo's
#            workflow runs (6 requests per run), structured JSON log lines.
#     -> log metric `workflow_staleness_alerts` (label workflow) -> policy "Critical workflow
#        missed its schedule" (26h window: one open incident per stale workflow at a daily
#        cadence) -> the EXISTING email channel.
#     -> log metric `workflow_staleness_heartbeat` -> absence policy "Workflow staleness check
#        silent" (30h).
#
# No new Cloud Scheduler job (GG, S38): the free tier is 3 jobs per billing account and this
# project already has 4. The only IAM change is run.invoker for the existing failover-probe SA
# on this one job. Run this script BEFORE apply-failover-probe.sh so that the job exists.
#
# Image: the pinned `keep-failover-probe` image (python 3.11, exempt from the registry cleanup
# policy by its keep- tag), so no image is built or stored. The script needs only the standard
# library and is passed base64 in CHECK_SRC_B64. Re-run whenever the script changes.
#
# Prints no secret values (there are none) and no notification addresses.
#
# Usage: bash ops/probes/apply-workflow-staleness.sh
set -euo pipefail

ACCT="gaurav.gandhi1129@gmail.com"
PROJECT="reviewiq-prod-260813"
REGION="asia-south1"
JOB="workflow-staleness"
JOB_SA="workflow-staleness@${PROJECT}.iam.gserviceaccount.com"
STARTER_SA="failover-probe@${PROJECT}.iam.gserviceaccount.com" # the nightly job that starts this
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/cloud-run-source-deploy/review-iq:keep-failover-probe"
ALERT_METRIC="workflow_staleness_alerts"
BEAT_METRIC="workflow_staleness_heartbeat"
ALERT_POLICY="Critical workflow missed its schedule"
BEAT_POLICY="Workflow staleness check silent"
UPTIME_POLICY_NAME="Uptime failure [APP: Cloud Run direct] - Samidha Reviews" # its channel is the existing email channel
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${HERE}/../.." && pwd)"

g() { gcloud "$@" --account="${ACCT}" --project="${PROJECT}"; }

echo "== job service account (no roles, no secrets)"
if ! g iam service-accounts describe "${JOB_SA}" >/dev/null 2>&1; then
  g iam service-accounts create workflow-staleness --display-name="Workflow staleness check job (no roles)"
fi

echo "== cloud run job"
B64="$(base64 -w0 "${REPO}/scripts/check_workflow_staleness.py" 2>/dev/null ||
  base64 "${REPO}/scripts/check_workflow_staleness.py" | tr -d '\n')"
CODE="import base64,os;p='/app/scripts/check_workflow_staleness.py';exec(compile(base64.b64decode(os.environ['CHECK_SRC_B64']),p,'exec'),{'__name__':'__main__','__file__':p})"
COMMON=(--region="${REGION}" --image="${IMAGE}" --service-account="${JOB_SA}"
  --max-retries=0 --task-timeout=300s --cpu=1 --memory=512Mi
  --command=python "--args=^@^-c@${CODE}" --set-env-vars="CHECK_SRC_B64=${B64}")
if g run jobs describe "${JOB}" --region="${REGION}" >/dev/null 2>&1; then
  g run jobs update "${JOB}" "${COMMON[@]}"
else
  g run jobs create "${JOB}" "${COMMON[@]}"
fi

echo "== run.invoker on this job only, for the failover-probe job's SA (its nightly starter)"
g run jobs add-iam-policy-binding "${JOB}" --region="${REGION}" \
  --member="serviceAccount:${STARTER_SA}" --role=roles/run.invoker >/dev/null

echo "== log metrics"
if g logging metrics describe "${ALERT_METRIC}" >/dev/null 2>&1; then
  g logging metrics update "${ALERT_METRIC}" --config-from-file="${HERE}/workflow-staleness-metric.json"
else
  g logging metrics create "${ALERT_METRIC}" --config-from-file="${HERE}/workflow-staleness-metric.json"
fi
BFILTER='resource.type="cloud_run_job" AND resource.labels.job_name="'"${JOB}"'" AND jsonPayload.event="staleness_check_complete"'
BDESC="Heartbeat: the workflow staleness check ran to the end"
if g logging metrics describe "${BEAT_METRIC}" >/dev/null 2>&1; then
  g logging metrics update "${BEAT_METRIC}" --description="${BDESC}" --log-filter="${BFILTER}"
else
  g logging metrics create "${BEAT_METRIC}" --description="${BDESC}" --log-filter="${BFILTER}"
fi

echo "== alert policies (existing email channel, discovered from the uptime policy; not printed)"
CHANNEL="$(g monitoring policies list --filter="displayName=\"${UPTIME_POLICY_NAME}\"" \
  --format='value(notificationChannels[0])')"
if [[ -z "${CHANNEL}" ]]; then
  echo "ERROR: could not discover the existing notification channel; refusing to create an unrouted alert." >&2
  exit 1
fi
TMP="$(mktemp)"
trap 'rm -f "${TMP}"' EXIT
upsert_policy() { # display name, metric, template
  sed -e "s#__CHANNEL__#${CHANNEL}#" -e "s#__METRIC__#$2#" -e "s#__NAME__#$1#" "${HERE}/$3" >"${TMP}"
  local existing
  existing="$(g monitoring policies list --filter="displayName=\"$1\"" --format='value(name)')"
  if [[ -n "${existing}" ]]; then
    g monitoring policies update "${existing}" --policy-from-file="${TMP}" >/dev/null
  else
    g monitoring policies create --policy-from-file="${TMP}" >/dev/null
  fi
}
upsert_policy "${ALERT_POLICY}" "${ALERT_METRIC}" workflow-staleness-alert-policy.json
upsert_policy "${BEAT_POLICY}" "${BEAT_METRIC}" workflow-staleness-heartbeat-policy.json
echo "done. Then: bash ops/probes/apply-failover-probe.sh (it starts this job nightly)."
echo "Run now: gcloud run jobs execute ${JOB} --region=${REGION} --project=${PROJECT} --account=${ACCT} --wait"
