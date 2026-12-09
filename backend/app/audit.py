"""Audit log (gate G1a): one JSON line per action, printed to stdout.

Cloud Run sends printed lines to Cloud Logging; a sink that filters on the marker field
(jsonPayload.audit = true) routes them to the locked mna-audit bucket (set up in step 5, not here).

The log records actions, never content: who did what to which file or deal, not what the file,
sheet, question or answer said. Only the fields in FIELDS (plus AI_FIELDS on ai.request) can reach
a line; anything else handed to event() is dropped. Values are flattened to one short line, and a
value that looks like a Google token, a session cookie or a bearer header is replaced.
"""
from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone

MARKER = "audit"  # the sink filters on jsonPayload.audit = true
FIELDS = ("time", "user", "action", "result", "http_status", "deal", "file_id", "file_name",
          "request_id", "agent")  # no ip: not kept (by design); Cloud Run's request log has it
AI_FIELDS = ("provider", "region", "refused")  # ai.request only: never the prompt or the answer
ACTIONS = frozenset({
    "auth.start", "auth.signin", "auth.denied", "auth.signout", "auth.required", "app.session", "page.view",
    "drive.list", "drive.view", "drive.download", "drive.upload",
    "workbook.open", "workbook.download", "export.model", "ai.request", "ai.status", "ai.compliance", "audit.view", "other"})
RESULTS = ("ok", "denied", "error")
MAX_LEN = 300

# Route -> action, per the Scope table of the G1a action plan. Anything not listed is "other",
# so a new route is logged without anyone remembering to add it here.
ROUTES = [(m, re.compile(p), a) for m, p, a in (
    ("GET", r"/auth/login", "auth.start"),  # the sign-in page, or the hand-off to Google
    ("GET", r"/auth/microsoft/login", "auth.start"),  # the hand-off to Microsoft
    ("GET", r"/auth/callback", "auth.signin"),  # the route itself switches a refused sign-in to auth.denied
    ("GET", r"/auth/microsoft/callback", "auth.signin"),  # Microsoft sign-in (test tenant); same rule
    ("GET", r"/auth/logout", "auth.signout"),
    ("GET", r"/api/drive/files", "drive.list"),
    ("GET", r"/api/drive/files/(?P<file_id>[A-Za-z0-9_-]+)", "drive.view"),
    ("GET", r"/api/drive/files/(?P<file_id>[A-Za-z0-9_-]+)/table", "drive.view"),
    ("GET", r"/api/drive/files/(?P<file_id>[A-Za-z0-9_-]+)/content", "drive.download"),
    ("POST", r"/api/drive/upload", "drive.upload"),
    ("GET", r"/api/workbook/[^/]+/open", "workbook.open"),
    ("GET", r"/api/workbook/[^/]+", "workbook.download"),  # a workpaper exported from Sheets as .xlsx
    ("POST", r"/api/export/model", "export.model"),
    ("GET", r"/api/export/scenario", "export.model"),  # a fixed case as an Excel model (no reader input)
    ("POST", r"/api/repository/summary", "ai.request"),
    # Not in the Scope table, but they read deal data, so they get a real name
    ("GET", r"/api/source", "drive.view"),  # the workpaper cells behind a number on a screen
    ("GET", r"/api/sources", "drive.list"),  # the files for one screen of a deal
    ("GET", r"/api/projects", "drive.list"),  # every deal, with file counts
    ("GET", r"/api/repository", "drive.list"),  # targets and comparables across deals
    ("GET", r"/api/audit", "audit.view"),  # reading the audit log is itself logged
    ("GET", r"/api/me", "app.session"),  # a page checking who is signed in
    ("GET", r"/api/inference/status", "ai.status"),  # a page checking whether AI is on (never a model call)
    ("GET", r"/api/compliance/status", "ai.compliance"),  # Settings reading each deal's AI compliance (never a model call)
    ("GET", r"/api/compliance/preview", "ai.compliance"),  # Settings trying a deal's settings before a pull request (no write)
)]

# Google access tokens (ya29.), refresh tokens (1//0), ID tokens and other JWTs (eyJ...), Fernet
# tokens such as the session cookie (gAAAAA), and bearer headers.
_SECRET_RE = re.compile(r"ya29\.|1//0|gAAAAA|eyJ[A-Za-z0-9_-]{8,}\.|bearer\s", re.I)


def write(line: str) -> None:
    """Where lines go. Cloud Run forwards stdout to Cloud Logging. Tests replace this."""
    print(line, flush=True)


def _clean(value):
    """A loggable scalar, or None. Containers and bytes are never logged."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())[:MAX_LEN]  # one line, bounded
    if _SECRET_RE.search(value):
        return "[redacted]"
    return value or None


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def result_for(status: int) -> str:
    if status in (401, 403):
        return "denied"
    return "ok" if status < 400 else "error"


def action_for(method: str, path: str) -> tuple[str, str | None]:
    """(action, file id from the path or None). Unknown routes are 'other'."""
    for m, pattern, action in ROUTES:
        hit = pattern.fullmatch(path) if m == method.upper() else None
        if hit:
            return action, hit.groupdict().get("file_id")
    return "other", None


def request_fields(headers, client) -> dict:
    """request_id and agent from the incoming request. request_id reuses Cloud Run's trace id when present, so a
    line can be matched to Cloud Run's own request log (which holds the caller's address, kept 30 days).
    IP addresses are not kept in the audit log (by design): they are personal information."""
    trace = (headers.get("x-cloud-trace-context") or "").split("/", 1)[0]
    return {"request_id": trace if re.fullmatch(r"[0-9a-fA-F]{8,64}", trace) else secrets.token_hex(16),
            "agent": headers.get("user-agent")}


def event(**fields) -> dict:
    """One audit event. Only FIELDS are kept (AI_FIELDS under 'ai' on ai.request); everything else is dropped."""
    ev = {k: _clean(fields.get(k)) for k in FIELDS}
    ev["time"] = ev["time"] or now()
    ev["user"] = ev["user"].lower() if isinstance(ev["user"], str) and ev["user"] != "[redacted]" else "anonymous"
    if ev["action"] not in ACTIONS:
        ev["action"] = "other"
    if ev["result"] not in RESULTS:
        ev["result"] = result_for(ev["http_status"]) if isinstance(ev["http_status"], int) else "error"
    if not isinstance(ev["http_status"], int) or isinstance(ev["http_status"], bool):
        ev["http_status"] = None
    ai = fields.get("ai")
    if ev["action"] == "ai.request" and isinstance(ai, dict):
        ev["ai"] = {k: _clean(ai.get(k)) for k in AI_FIELDS}
    ev[MARKER] = True
    return ev


def emit(ev: dict) -> None:
    write(json.dumps(ev, ensure_ascii=False, separators=(",", ":")))


def log(**fields) -> dict:
    """Build an event from fields and write it as one line. Returns the event."""
    ev = event(**fields)
    emit(ev)
    return ev
