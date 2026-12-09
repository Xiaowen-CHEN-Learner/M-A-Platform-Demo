#!/usr/bin/env bash
# G1a step 6: the Auditor role for Microsoft sign-ins. Run with the Azure CLI (az), signed in as an admin of the
# Microsoft (Entra) tenant you are setting up:  az login --tenant <tenant id>
#
#   bash setup_ms_auditor_role.sh MS_CLIENT_ID [user@org.com ...]
#
# MS_CLIENT_ID is the app's Application (client) ID: MS_CLIENT_ID in .github/workflows/deploy.yml.
#
# In the tenant that owns the app registration (today the owner's tenant; after hand-over, the client's):
#   1. adds an app role "Auditor" to the registration, if it isn't there yet;
# In any tenant that uses the app (the owner's, the client's):
#   2. makes sure the app is listed under Enterprise applications;
#   3. gives the Auditor role to each user named on the command line.
#
# Who can do this: only that tenant's own admins. An admin can only give the role to people in their own tenant.
# Microsoft then puts the role in the person's signed sign-in token; the app reads it there (backend/app/msauth.py)
# and, for the audit log, also asks the person to have signed in within the last hour.
# To remove someone: Entra admin centre > Enterprise applications > the app > Users and groups > remove.
# The person must also be on MS_ALLOWED_EMAILS, and their tenant on MS_ALLOWED_TENANTS (deploy.yml); the role adds
# audit-log reading only.
set -euo pipefail

APP_ID="${1:?Usage: bash setup_ms_auditor_role.sh MS_CLIENT_ID [user@org.com ...]}"; shift
ROLE="${AUDIT_ROLE:-Auditor}"
PY="$(command -v python3 || command -v python)"
GRAPH="https://graph.microsoft.com/v1.0"
TENANT="$(az account show --query tenantId -o tsv)"
echo "Tenant $TENANT · app $APP_ID · role $ROLE"

echo "1/3 Role on the app registration…"
APP_OBJ="$(az ad app list --filter "appId eq '$APP_ID'" --query '[0].id' -o tsv 2>/dev/null || true)"
if [ -n "$APP_OBJ" ]; then
  ROLES="$(az rest --method GET --uri "$GRAPH/applications/$APP_OBJ?\$select=appRoles" --query appRoles -o json)"
  NEW="$(ROLES="$ROLES" ROLE="$ROLE" "$PY" -c '
import json, os, uuid
roles = json.loads(os.environ["ROLES"] or "[]")
if any(r.get("value") == os.environ["ROLE"] for r in roles):
    print("")
else:
    roles.append({"allowedMemberTypes": ["User"], "id": str(uuid.uuid4()), "isEnabled": True,
                  "value": os.environ["ROLE"], "displayName": os.environ["ROLE"],
                  "description": "Can read the M&A Diligence Platform audit log (read-only)."})
    print(json.dumps({"appRoles": roles}))')"
  if [ -n "$NEW" ]; then
    printf '%s' "$NEW" > "${TMPDIR:-/tmp}/approles.json"
    az rest --method PATCH --uri "$GRAPH/applications/$APP_OBJ" --headers "Content-Type=application/json" \
      --body "@${TMPDIR:-/tmp}/approles.json" >/dev/null
    rm -f "${TMPDIR:-/tmp}/approles.json"
    echo "  added $ROLE"
  else
    echo "  $ROLE already there"
  fi
else
  echo "  the app registration lives in another tenant; its owner adds the role there (skipped)"
fi

echo "2/3 Enterprise application in this tenant…"
SP="$(az ad sp list --filter "appId eq '$APP_ID'" --query '[0].id' -o tsv 2>/dev/null || true)"
if [ -z "$SP" ]; then
  SP="$(az ad sp create --id "$APP_ID" --query id -o tsv)"
  echo "  added"
else
  echo "  already there"
fi
ROLE_ID=""
for i in 1 2 3 4 5 6; do  # a new role can take a moment to reach the enterprise application
  ROLE_ID="$(az rest --method GET --uri "$GRAPH/servicePrincipals/$SP?\$select=appRoles" -o json \
    | ROLE="$ROLE" "$PY" -c 'import json,os,sys; print(next((r["id"] for r in json.load(sys.stdin)["appRoles"] if r["value"]==os.environ["ROLE"]), ""))')"
  [ -n "$ROLE_ID" ] && break; sleep 10
done
[ -n "$ROLE_ID" ] || { echo "  $ROLE isn't on the app yet. Ask the app's owner to run step 1, then re-run."; exit 1; }

echo "3/3 Auditors…"
[ "$#" -gt 0 ] || echo "  nobody named; give the role later here or in Entra (Enterprise applications > Users and groups)"
for U in "$@"; do
  UID_="$(az ad user show --id "$U" --query id -o tsv 2>/dev/null || true)"
  if [ -z "$UID_" ]; then echo "  $U: not found in this tenant (their own admin gives them the role)"; continue; fi
  HAVE="$(az rest --method GET --uri "$GRAPH/servicePrincipals/$SP/appRoleAssignedTo" -o json \
    | UID_="$UID_" ROLE_ID="$ROLE_ID" "$PY" -c 'import json,os,sys; print(any(a["principalId"]==os.environ["UID_"] and a["appRoleId"]==os.environ["ROLE_ID"] for a in json.load(sys.stdin)["value"]))')"
  if [ "$HAVE" = "True" ]; then echo "  $U already an auditor"; continue; fi
  az rest --method POST --uri "$GRAPH/servicePrincipals/$SP/appRoleAssignedTo" --headers "Content-Type=application/json" \
    --body "{\"principalId\": \"$UID_\", \"resourceId\": \"$SP\", \"appRoleId\": \"$ROLE_ID\"}" >/dev/null
  echo "  $U is now an auditor (takes effect at their next sign-in)"
done
echo "Done."
