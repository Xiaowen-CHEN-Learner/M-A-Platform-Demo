#!/usr/bin/env bash
# G1a step 5: the locked audit log. Run in Google Cloud Shell, as the project owner.
#   Set up (step 5):  bash setup_audit_log.sh YOUR_PROJECT_ID_OR_NUMBER
#   Lock only:        bash setup_audit_log.sh YOUR_PROJECT_ID_OR_NUMBER lock
# Set-up ends by locking the bucket (by design: an audit log is never mutable). Safe to re-run: what
# already exists is updated, not duplicated, and a locked bucket is left as it is.
# Locking is permanent: entries can't be deleted early, retention can't be shortened, and the bucket can only be
# deleted once it is empty. The lock command shows the settings and asks you to type a confirmation first.
#
# The app prints one JSON line per action with "audit": true (backend/app/audit.py). This script:
#   1. creates the log bucket mna-audit in Montréal, with the agreed retention;
#   2. adds a sink that sends only those audit lines, from the app's Cloud Run service, to that bucket, and keeps
#      them out of the project's general log, so the audit log lives only in mna-audit;
#   3. lets the auditor group read that bucket only (no other logs, no other buckets), in Logs Explorer and in the
#      app's Audit panel. The app reads for the panel through its own reader account (mna-audit-reader), which can
#      read this bucket and look up the group's members, nothing else. Who is an auditor is managed in the group.
set -euo pipefail

# ---- settings: fill in from the step 1 decisions (G1a action plan, "Decisions needed before the build") ----
REGION="${REGION:-northamerica-northeast1}"   # Montréal. If log buckets aren't offered here, use the app's region
RETENTION_DAYS="${RETENTION_DAYS:-365}"         # 1 year. Fixed for good once the bucket is locked
AUDIT_GROUP="${AUDIT_GROUP:-}"                  # the Auditor Google group, e.g. auditor@example.com.
                                                # Must exist; add people to it in Google Groups or the Admin console.
                                                # Same value as AUDIT_GROUP in deploy.yml.
READER_SA_NAME="mna-audit-reader"               # the app's read-only account for the Audit panel
SERVICE="mna-platform"                          # the Cloud Run service (deploy.yml)
BUCKET="mna-audit"
SINK="mna-audit-sink"
# ------------------------------------------------------------------------------------------------------------

PROJECT_ID="${1:?Usage: bash setup_audit_log.sh YOUR_PROJECT_ID}"
if [[ "$PROJECT_ID" =~ ^[0-9]+$ ]]; then
  PROJECT_ID="$(gcloud projects describe "$PROJECT_ID" --format='value(projectId)')"
fi
gcloud config set project "$PROJECT_ID" >/dev/null
BUCKET_PATH="projects/$PROJECT_ID/locations/$REGION/buckets/$BUCKET"
FILTER="jsonPayload.audit=true AND resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"$SERVICE\""

lock_bucket() {
  echo "Lock $BUCKET in project $PROJECT_ID ($REGION)"
  gcloud logging buckets describe "$BUCKET" --location="$REGION" >/dev/null 2>&1 || {
    echo "  $BUCKET doesn't exist in $REGION yet. Run the set-up first."; return 1; }
  if [ "$(gcloud logging buckets describe "$BUCKET" --location="$REGION" --format='value(locked)')" = "True" ]; then
    echo "  Already locked. Nothing to do."; return 0
  fi
  DAYS="$(gcloud logging buckets describe "$BUCKET" --location="$REGION" --format='value(retentionDays)')"
  OLDEST="$(gcloud logging read 'jsonPayload.audit=true' --bucket="$BUCKET" --location="$REGION" --view=_AllLogs             --order=asc --limit=1 --freshness=400d --format='value(timestamp)' 2>/dev/null || true)"
  echo "  Retention: $DAYS days (this can never be shortened after the lock)"
  echo "  Oldest audit line in the bucket: ${OLDEST:-none yet}"
  echo
  echo "Locking is permanent. Type LOCK $BUCKET to lock it, or anything else to stop:"
  read -r ANSWER
  if [ "$ANSWER" != "LOCK $BUCKET" ]; then
    echo "Not locked."; return 1
  fi
  gcloud logging buckets update "$BUCKET" --location="$REGION" --locked
  echo "Locked. Record it in the change log and tick the acceptance test (shortening retention should now fail)."
}

if [ "${2:-}" = "lock" ]; then  # lock only (e.g. if you stopped at the confirmation during set-up)
  lock_bucket; exit $?
fi

RUNTIME_SA="${RUNTIME_SA:-mna-run@$PROJECT_ID.iam.gserviceaccount.com}"   # the account the app runs as (deploy.yml)
READER_SA="$READER_SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
echo "Project $PROJECT_ID · bucket $BUCKET in $REGION · retention $RETENTION_DAYS days · auditors: ${AUDIT_GROUP:-owner only}"

echo "1/4 Log bucket…"
gcloud services enable logging.googleapis.com
if gcloud logging buckets describe "$BUCKET" --location="$REGION" >/dev/null 2>&1; then
  LOCKED="$(gcloud logging buckets describe "$BUCKET" --location="$REGION" --format='value(locked)')"
  if [ "$LOCKED" = "True" ]; then
    echo "  $BUCKET is locked; retention left as it is."
  else
    gcloud logging buckets update "$BUCKET" --location="$REGION" --retention-days="$RETENTION_DAYS" >/dev/null
    echo "  $BUCKET exists; retention set to $RETENTION_DAYS days."
  fi
else
  if ! gcloud logging buckets create "$BUCKET" --location="$REGION" --retention-days="$RETENTION_DAYS" \
         --description="G1a audit log: who did what, never content. Lock after one clean week (step 8)."; then
    echo "Could not create the bucket in $REGION. If Cloud Logging doesn't offer log buckets there, re-run with"
    echo "REGION set to the app's current region; the plan says to recreate the bucket at the C1 move."
    exit 1
  fi
fi

echo "2/4 Sink (audit lines from $SERVICE only)…"
if gcloud logging sinks describe "$SINK" >/dev/null 2>&1; then
  gcloud logging sinks update "$SINK" "logging.googleapis.com/$BUCKET_PATH" --log-filter="$FILTER" >/dev/null
else
  gcloud logging sinks create "$SINK" "logging.googleapis.com/$BUCKET_PATH" --log-filter="$FILTER" \
    --description="G1a: route audit lines to $BUCKET" >/dev/null
fi
# A sink to a log bucket in the same project needs no extra permission for its writer.

# Keep the audit log separate: audit lines go only to mna-audit, not also to the project's general log (_Default),
# where anyone with project-wide log access could read them (by design). Added after the sink above,
# so no line is dropped in between.
if gcloud logging sinks describe _Default --format='value(exclusions[].name)' | grep -qw "mna-audit-lines"; then
  echo "  audit lines already kept out of the general log"
else
  gcloud logging sinks update _Default --add-exclusion="name=mna-audit-lines,filter=$FILTER" >/dev/null
  echo "  audit lines kept out of the general log"
fi

echo "3/4 Readers (this bucket only)…"
# viewAccessor on the bucket's _AllLogs view, limited by an IAM condition: readers can read this bucket and nothing else.
grant_reader() {
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="$1" --role=roles/logging.viewAccessor     --condition="expression=resource.name == \"$BUCKET_PATH/views/_AllLogs\",title=mna-audit read only,description=G1a audit log readers"     >/dev/null
  echo "  $1 can read $BUCKET"
}
if [ -n "$AUDIT_GROUP" ]; then
  gcloud services enable cloudidentity.googleapis.com iamcredentials.googleapis.com
  grant_reader "group:$AUDIT_GROUP"
  # The app's reader account: reads this bucket for the Audit panel, after checking the person is in the group.
  gcloud iam service-accounts describe "$READER_SA" >/dev/null 2>&1 ||     gcloud iam service-accounts create "$READER_SA_NAME" --display-name="Audit log reader (app)"       --description="Reads the mna-audit bucket for the app's Audit panel. No other access." >/dev/null
  grant_reader "serviceAccount:$READER_SA"
  # The app (running as RUNTIME_SA) may borrow the reader account; no key is ever made.
  gcloud iam service-accounts add-iam-policy-binding "$READER_SA" --member="serviceAccount:$RUNTIME_SA"     --role=roles/iam.serviceAccountTokenCreator >/dev/null
  # The reader account joins the group so it can look up who else is in it.
  gcloud identity groups memberships add --group-email="$AUDIT_GROUP" --member-email="$READER_SA" >/dev/null 2>&1 || true
  echo "  $RUNTIME_SA may use $READER_SA; $READER_SA is in $AUDIT_GROUP"
else
  echo "  no auditor group given (the project owner can read it already)"
fi

echo "4/4 Lock (permanent)…"
lock_bucket || echo "  Stopped before the lock. Lock later with: bash setup_audit_log.sh $PROJECT_ID lock"
echo
echo "Done. Now use the deployed app once, wait up to 5 minutes, then check a line arrived:"
echo "  gcloud logging read 'jsonPayload.audit=true' --bucket=$BUCKET --location=$REGION --view=_AllLogs --limit=5"
