#!/usr/bin/env bash
# Step 3 of the Cloud Run setup: store the sign-in secrets in Secret Manager.
# Run in Google Cloud Shell:  bash setup_secrets.sh
# It asks for the OAuth client secret (input hidden) and generates the session key itself.
set -euo pipefail
gcloud config get-value project
read -r -s -p "Paste the OAuth client secret for 'MNA Platform Web', then press Enter: " CLIENT_SECRET; echo
[ -n "$CLIENT_SECRET" ] || { echo "No secret entered."; exit 1; }
SESSION_KEY="$(python3 -c 'import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
put() {
  if gcloud secrets describe "$1" >/dev/null 2>&1; then
    printf '%s' "$2" | gcloud secrets versions add "$1" --data-file=- >/dev/null
  else
    printf '%s' "$2" | gcloud secrets create "$1" --replication-policy=automatic --data-file=- >/dev/null
  fi
  echo "Stored secret: $1"
}
put oauth-client-secret "$CLIENT_SECRET"
put session-key "$SESSION_KEY"
echo "Done. Nothing secret was printed or saved in this terminal."
