#!/usr/bin/env bash
# One-time Google Cloud setup for the M&A Diligence Platform prototype.
# Run in Google Cloud Shell:  bash setup_gcp.sh YOUR_PROJECT_ID_OR_NUMBER [REGION]
# Safe to re-run: steps that already exist are skipped.
set -euo pipefail

PROJECT_ID="${1:?Usage: bash setup_gcp.sh YOUR_PROJECT_ID}"
REGION="${2:-us-east4}"   # prototype: us-east4 (N. Virginia). Live version: northamerica-northeast1 (Montréal)
GH_REPO="Xiaowen-CHEN-Learner/M-A-Platform-Demo"    # exact case, as GitHub reports it
DEPLOYER="gh-deployer"
RUNTIME="mna-run"

# Accepts the project ID or the project number.
if [[ "$PROJECT_ID" =~ ^[0-9]+$ ]]; then
  PROJECT_ID="$(gcloud projects describe "$PROJECT_ID" --format='value(projectId)')"
fi
gcloud config set project "$PROJECT_ID" >/dev/null
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
BILLING="$(gcloud beta billing projects describe "$PROJECT_ID" --format='value(billingEnabled)' 2>/dev/null || echo unknown)"
echo "Project $PROJECT_ID ($PROJECT_NUMBER), billing enabled: $BILLING"
[ "$BILLING" = "True" ] || echo "WARNING: billing must be enabled for Cloud Run. Link a billing account, then re-run."

echo "1/5 Enabling APIs…"
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com \
  drive.googleapis.com iamcredentials.googleapis.com sts.googleapis.com iam.googleapis.com

echo "2/5 Container registry…"
gcloud artifacts repositories describe mna-platform --location="$REGION" >/dev/null 2>&1 || \
  gcloud artifacts repositories create mna-platform --repository-format=docker --location="$REGION" \
    --description="M&A Diligence Platform images"

echo "3/5 Service accounts…"
gcloud iam service-accounts describe "$DEPLOYER@$PROJECT_ID.iam.gserviceaccount.com" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "$DEPLOYER" --display-name="GitHub Actions deployer"
gcloud iam service-accounts describe "$RUNTIME@$PROJECT_ID.iam.gserviceaccount.com" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "$RUNTIME" --display-name="M&A platform runtime (Cloud Run)"
for ROLE in roles/run.admin roles/artifactregistry.writer; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$DEPLOYER@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="$ROLE" --condition=None >/dev/null
done
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME@$PROJECT_ID.iam.gserviceaccount.com" \
  --member="serviceAccount:$DEPLOYER@$PROJECT_ID.iam.gserviceaccount.com" --role=roles/iam.serviceAccountUser >/dev/null
gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$RUNTIME@$PROJECT_ID.iam.gserviceaccount.com" \
  --role=roles/secretmanager.secretAccessor --condition=None >/dev/null

echo "4/5 Keyless GitHub → Google Cloud link (Workload Identity Federation)…"
gcloud iam workload-identity-pools describe github --location=global >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools create github --location=global --display-name="GitHub Actions"
gcloud iam workload-identity-pools providers describe github-repo --location=global --workload-identity-pool=github >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools providers create-oidc github-repo --location=global --workload-identity-pool=github \
    --display-name="M-A-Platform-Demo repo" --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
    --attribute-condition="assertion.repository=='$GH_REPO'"
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER@$PROJECT_ID.iam.gserviceaccount.com" --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/github/attribute.repository/$GH_REPO" >/dev/null

echo "5/5 Done. Send these values back (none of them is a secret):"
echo "  GCP_PROJECT_ID=$PROJECT_ID"
echo "  GCP_REGION=$REGION"
echo "  GCP_WIF_PROVIDER=projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/github/providers/github-repo"
echo "  GCP_DEPLOYER_SA=$DEPLOYER@$PROJECT_ID.iam.gserviceaccount.com"
echo "  GCP_RUNTIME_SA=$RUNTIME@$PROJECT_ID.iam.gserviceaccount.com"
