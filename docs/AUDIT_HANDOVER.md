# Audit log: setting it up in a new copy (client hand-over)

The audit log records who did what in the app, never file contents. It is kept in a locked Cloud Logging bucket and read in the app's **Audit log** panel (Settings & access) or in Google Cloud's Logs Explorer. Who may read it is managed outside the code:

| Signs in with | Who is an auditor | Managed by |
|---|---|---|
| Google | Direct members of the **Auditor** Google group | The group's owners (Google Groups / Admin console) |
| Microsoft | People given the **Auditor** app role | The admin of the home tenant (`MS_HOME_TENANT`), where people from other organisations are guests; if it is unset, each organisation's own admin |

Everyone must also be allowed to sign in at all (`ALLOWED_EMAILS`, or `MS_ALLOWED_EMAILS` plus `MS_ALLOWED_TENANTS`, in `deploy.yml`). Every opening of the log is itself logged (`audit.view`).

## Steps for a new copy

1. **Google Cloud (project owner, Cloud Shell).** Create a Google group for auditors in the client's Google organisation and add its members. Then run:
   ```bash
   AUDIT_GROUP=auditor@client.example bash infra/setup_audit_log.sh CLIENT_PROJECT_ID
   ```
   This does the following:
   - creates the locked bucket `mna-audit` in Montréal, with 365 days' retention;
   - routes the app's audit lines to the bucket and keeps them out of the general log;
   - gives the group read access to this bucket only;
   - creates the app's reader account `mna-audit-reader` and lets the app use it, with no key.

   Locking is permanent; the script asks you to type a confirmation first.
2. **Microsoft (Entra admin, Azure CLI).** In the tenant that owns the app registration, run:
   ```bash
   az login --tenant CLIENT_TENANT_ID
   bash infra/setup_ms_auditor_role.sh MS_CLIENT_ID first.auditor@client.example second.auditor@client.example
   ```
   It adds the Auditor role to the app and gives it to the people named. Any other organisation that signs in to the app runs the same command in its own tenant, for its own people. Its admin can also do this by hand: Entra admin centre › Enterprise applications › the app › Users and groups › Add, role **Auditor**. On the free Entra plan the role goes to individual people. With Entra ID P1 or above, it can go to a Microsoft group, so a hand-over is a membership change.
3. **`deploy.yml`.** Set `AUDIT_GROUP` to the group's address and `AUDIT_ROLE` to the role's name (default `Auditor`). The bucket path and the reader account are built from the project ID.
4. **Check.** As an auditor, open Settings & access › Audit log and select Show. As a non-auditor, the same panel says you don't have access.

## Removing someone
- **Google sign-in:** remove them from the group. This takes effect on their next request.
- **Microsoft sign-in:** remove their role assignment in Entra. Audit access already requires a sign-in within the last hour, so their access ends within the hour. Taking them off `MS_ALLOWED_EMAILS` ends all access at once.
