"""The app's own read-only Google access: Drive for Microsoft sign-ins (they have no Google token), and the audit log
reader (AUDIT_READ), borrowed only after the auditor-group check in main.py.

No key file exists. On Cloud Run the app runs as a service account; it asks Google for a short-lived
token that carries only the read-only Drive scope, by impersonating itself. That needs the IAM Credentials
API on, and the role Service Account Token Creator granted to the service account on itself. The folder
must also be shared with the service account (a member of the shared drive).
"""
from __future__ import annotations

import threading
import time
from datetime import timezone

READONLY = ["https://www.googleapis.com/auth/drive.readonly"]
AUDIT_READ = ["https://www.googleapis.com/auth/logging.read",
              "https://www.googleapis.com/auth/cloud-identity.groups.readonly"]
_lock = threading.Lock()
_cache: dict = {}  # (service account, scopes) -> (token, expiry)


def _fresh(sa: str, scopes: list) -> tuple[str, float]:
    import google.auth
    from google.auth import impersonated_credentials
    from google.auth.transport import requests as google_requests
    source, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    creds = impersonated_credentials.Credentials(
        source_credentials=source, target_principal=sa, target_scopes=scopes, lifetime=3600)
    creds.refresh(google_requests.Request())
    return creds.token, creds.expiry.replace(tzinfo=timezone.utc).timestamp()


def token(sa: str, scopes: list = READONLY) -> str:
    """A read-only access token for service account `sa` (Drive by default), reused until two minutes before it expires."""
    if not sa:
        raise RuntimeError("service account is not set")
    key = (sa, tuple(scopes))
    with _lock:
        tok, exp = _cache.get(key, (None, 0.0))
        if tok and exp - 120 > time.time():
            return tok
        tok, exp = _fresh(sa, scopes)
        _cache[key] = (tok, exp)
        return tok
