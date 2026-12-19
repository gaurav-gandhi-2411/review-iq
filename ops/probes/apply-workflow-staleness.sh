#!/usr/bin/env bash
# Idempotent create/update of the GCP-hosted check for MISSED critical GitHub workflow runs (S38).
# Same pattern as ops/probes/apply-failover-probe.sh.
#
#   [Cloud Scheduler `workflow-staleness-3h` (every 3h at :07) -- only with CREATE_SCHEDULER=1]
#     -> run.googleapis.com jobs :run (OAuth as SA workflow-staleness-sched, run.invoker on the JOB only)
#       -> Cloud Run Job `workflow-staleness` (SA workflow-staleness: NO roles, NO secrets)
#         -> scripts/check_workflow_staleness.py: unauthenticated GET of the public repo's
#            workflow runs (6 requests per run), structured JSON log lines.
#     -> log metric `workflow_staleness_alerts` (label workflow) -> policy "Critical workflow
#        missed its schedule" -> the EXISTING email channel.
#     -> log metric `workflow_staleness_heartbeat` -> absence policy "Workflow staleness check
#        silent" (13h), ENABLED ONLY WHEN THE SCHEDULER EXISTS (without a trigger it would
#        always fire).
#
# Why the scheduler is opt-in: Cloud Scheduler's free tier is 3 jobs per BILLING ACCOUNT, and
# this project alone already holds 4 (two paused; paused jobs still count). A fifth job costs
# $0.10 per month, which the no-paid-spend rule leaves to GG. Without it, the job runs only when
# executed by hand.
#
# Image: the pinned `keep-failover-probe` image (python 3.11, exempt from the registry cleanup
# policy by its keep- tag), so no image is built or stored for this. The script needs only the
# standard library and is passed base64 in CHECK_SRC_B64 (as the failover probe's inline mode).
# Re-run this script whenever scripts/check_workflow_staleness.py changes.
#
# Prints no secret values (there are none) and no notification addresses.
#
# Usage: bash ops/probes/apply-workflow-staleness.sh
#        CREATE_SCHEDULER=1 bash ops/probes/apply-workflow-staleness.sh   # GG decision: $0.10/month
set -euo pipefail

ACCT="gaurav.gandhi1129@gmail.com"
PROJECT="reviewiq-prod-260813"
REGION="asia-south1"
JOB="workflow-staleness"
SCHED="workflow-staleness-3h"
SCHEDULE="7 */3 * * *"
JOB_SA="workflow-staleness@${PROJECT}.iam.gserviceaccount.com"
SCHED_SA="workflow-staleness-sched@${PROJECT}.iam.gserviceaccount.com"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/cloud-run-source-deploy/review-iq:keep-failover-probe"
ALERT_METRIC="workflow_staleness_alerts"
BEAT_METRIC="workflow_staleness_heartbeat"
ALERT_POLICY="Critical workflow missed its schedule"
BEAT_POLICY="Workflow staleness check silent"
UPTIME_POLICY_NAME="Uptime failure [APP: Cloud Run direct] - Samidha Reviews" # its channel is the existing email channel (renamed in the S37 EDGE/APP split)
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "${HERE}/../.." && pwd)"

g() { gcloud "$@" --account="${ACCT}" --project="${PROJECT}"; }

ensure_sa() { # name, display name; created with no roles
  if ! g iam service-accounts describe "$1@${PROJECT}.iam.gserviceaccount.com" >/dev/null 2>&1; then
    g iam service-accounts create "$1" --display-name="$2"
  fi
}

echo "== job service account (no roles, no secrets)"
ensure_sa workflow-staleness "Workflow staleness check job (no roles)"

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

SCHED_EXISTS=0
if g scheduler jobs describe "${SCHED}" --location="${REGION}" >/dev/null 2>&1; then
  SCHED_EXISTS=1
fi
if [[ "${CREATE_SCHEDULER:-0}" == "1" ]]; then
  echo "== scheduler (CREATE_SCHEDULER=1)"
  ensure_sa workflow-staleness-sched "Workflow staleness scheduler (run.invoker on the job only)"
  g run jobs add-iam-policy-binding "${JOB}" --region="${REGION}" \
    --member="serviceAccount:${SCHED_SA}" --role=roles/run.invoker >/dev/null
  URI="https://run.googleapis.com/v2/projects/${PROJECT}/locations/${REGION}/jobs/${JOB}:run"
  SARGS=(--location="${REGION}" --schedule="${SCHEDULE}" --time-zone=Etc/UTC --uri="${URI}"
    --http-method=POST --oauth-service-account-email="${SCHED_SA}"
    --oauth-token-scope=https://www.googleapis.com/auth/cloud-platform)
  if [[ "${SCHED_EXISTS}" == "1" ]]; then
    g scheduler jobs update http "${SCHED}" "${SARGS[@]}"
  else
    g scheduler jobs create http "${SCHED}" "${SARGS[@]}"
  fi
  SCHED_EXISTS=1
else
  echo "== scheduler: not created (set CREATE_SCHEDULER=1; costs \$0.10/month, see header)"
fi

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
upsert_policy() { # display name, rendered file
  local existing
  existing="$(g monitoring policies list --filter="displayName=\"$1\"" --format='value(name)')"
  if [[ -n "${existing}" ]]; then
    g monitoring policies update "${existing}" --policy-from-file="$2" >/dev/null
  else
    g monitoring policies create --policy-from-file="$2" >/dev/null
  fi
}
sed -e "s#__CHANNEL__#${CHANNEL}#" -e "s#__METRIC__#${ALERT_METRIC}#" -e "s#__NAME__#${ALERT_POLICY}#" \
  "${HERE}/workflow-staleness-alert-policy.json" >"${TMP}"
upsert_policy "${ALERT_POLICY}" "${TMP}"
ENABLED="false"
[[ "${SCHED_EXISTS}" == "1" ]] && ENABLED="true"
sed -e "s#__CHANNEL__#${CHANNEL}#" -e "s#__METRIC__#${BEAT_METRIC}#" -e "s#__NAME__#${BEAT_POLICY}#" \
  -e "s#__ENABLED__#${ENABLED}#" "${HERE}/workflow-staleness-heartbeat-policy.json" >"${TMP}"
upsert_policy "${BEAT_POLICY}" "${TMP}"
echo "heartbeat policy enabled: ${ENABLED}"
echo "done. Run it now: gcloud run jobs execute ${JOB} --region=${REGION} --project=${PROJECT} --account=${ACCT} --wait"
