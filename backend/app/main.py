"""M&A Diligence Platform — prototype backend (Cloud Run).

Serves the built prototype site and a small Drive API. Every request needs a
sign-in by an allowlisted person. With a Google sign-in, Drive calls run *as the
signed-in person* (their own Drive permissions). With a Microsoft sign-in (off until
configured, see msauth.py) the person has no Google token, so reads go through the
app's own keyless, read-only service identity (appdrive.py); uploads stay Google-only.

Scope of this prototype (pre-P1): read the project folder tree, download files,
upload new files into ONE folder (UPLOAD_FOLDER_ID), and download Excel exports (a
workpaper exported from Google Sheets, or the dashboard's current inputs). No edits,
moves or deletes.

Environment (Cloud Run):
  OAUTH_CLIENT_ID        Google OAuth web client ID            (plain env)
  OAUTH_CLIENT_SECRET    its secret                            (Secret Manager)
  SESSION_KEY            Fernet key for the session cookie     (Secret Manager)
  ALLOWED_EMAILS         comma-separated team emails           (plain env)
  ROOT_FOLDER_ID         project folder on the shared drive    (plain env)
  UPLOAD_FOLDER_ID       the only folder uploads may go to     (plain env)
  PUBLIC_URL             https://… base URL of this service    (plain env)
  APP_DRIVE_SA           this service's own service account    (plain env; Microsoft sign-in only)
"""
from __future__ import annotations

import asyncio
import json
import csv
import io
import os
import re
import secrets
import sys
import time
import urllib.parse
from pathlib import Path

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from . import access, appdrive, audit, catalog, compliance, export_deal, export_xlsx, inference, msauth, repository, source_lookup, sources

CLIENT_ID = os.environ.get("OAUTH_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("OAUTH_CLIENT_SECRET", "")
FERNET = Fernet(os.environ["SESSION_KEY"].encode()) if os.environ.get("SESSION_KEY") else None
ALLOWED = {e.strip().lower() for e in os.environ.get("ALLOWED_EMAILS", "").split(",") if e.strip()}
ROOT = os.environ.get("ROOT_FOLDER_ID", "")
UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER_ID", "")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")
APP_DRIVE_SA = os.environ.get("APP_DRIVE_SA", "")
# The audit log reader (G1a step 6). All three are deploy settings (deploy.yml), so a client copy points at its own:
#   AUDIT_LOG_VIEW   the log's read view: projects/<project>/locations/<region>/buckets/<bucket>/views/_AllLogs
#   AUDIT_GROUP      Google sign-ins: the Google group whose direct members may open the log (the Auditor group)
#   AUDIT_ROLE       Microsoft sign-ins: the app role, assigned by the person's own Microsoft admin (default Auditor;
#                    infra/setup_ms_auditor_role.sh creates it)
#   AUDIT_READER_SA  a service account that can read that view and nothing else; the app borrows it only after the
#                    check above. Who is an auditor is managed in the group or in Microsoft, never in the code.
AUDIT_LOG_VIEW = os.environ.get("AUDIT_LOG_VIEW", "")
AUDIT_GROUP = os.environ.get("AUDIT_GROUP", "").strip().lower()
AUDIT_ROLE = os.environ.get("AUDIT_ROLE", "Auditor").strip()
AUDIT_READER_SA = os.environ.get("AUDIT_READER_SA", "")
AUDIT_MS_MAX_AGE = 3600  # Microsoft only reports the role at sign-in, so audit access needs a sign-in within the hour
# Roles (G1b, option A; backend/app/access.py). Switched on by ACCESS_GROUP_DOMAIN (deploy.yml): the Google domain of
# the role groups mna-administrator@, mna-superuser@, mna-user@ (the old mna-coowner@, mna-team@, mna-client@,
# mna-adviser@ still count). Microsoft sign-ins carry the app roles Administrator, SuperUser, User (the old CoOwner,
# Team, Client, Adviser still count) in their signed token. Unset: roles are not checked (the sign-in lists still are).
ROLE_TTL = 300  # Google group memberships are re-read every 5 minutes, so a removal takes effect within 5 minutes
SITE = Path(os.environ.get("SITE_DIR", Path(__file__).resolve().parent.parent / "site"))

SCOPES = "openid email https://www.googleapis.com/auth/drive"
COOKIE = "mna_session"
DRIVE = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3"
EXPORT_AS = {  # Google files download as PDF, except Sheets, which download as Excel so the cells stay usable
    "application/vnd.google-apps.document": "application/pdf",
    "application/vnd.google-apps.spreadsheet": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.google-apps.presentation": "application/pdf",
}
EXPORT_EXT = {"application/pdf": ".pdf", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx"}
MAX_UPLOAD = 25 * 1024 * 1024

app = FastAPI(title="M&A Diligence Platform (prototype)", docs_url=None, redoc_url=None, openapi_url=None)


# ---------- session (encrypted cookie; holds Google tokens) ----------

def _read_session(request: Request) -> dict | None:
    raw = request.cookies.get(COOKIE)
    if not raw or not FERNET:
        return None
    try:
        return json.loads(FERNET.decrypt(raw.encode(), ttl=12 * 3600))
    except (InvalidToken, ValueError):
        return None


def _write_session(resp: Response, data: dict) -> None:
    resp.set_cookie(COOKIE, FERNET.encrypt(json.dumps(data).encode()).decode(),
                    max_age=12 * 3600, httponly=True, secure=True, samesite="lax")


async def _access_token(request: Request, resp_cookies: dict) -> tuple[dict, str]:
    """Return (session, valid access token), refreshing it if needed."""
    s = _read_session(request)
    if not s:
        raise HTTPException(401, "Sign in required")
    if s.get("prov") == "ms":  # no Google token: read through the app's own read-only identity
        if not msauth.allowed(s.get("email", ""), s.get("tid", "")):  # removing someone from the list takes effect at once
            raise HTTPException(401, "Sign in required")
        try:
            return s, await asyncio.to_thread(appdrive.token, APP_DRIVE_SA)
        except Exception as e:
            print(json.dumps({"severity": "ERROR", "message": "app Drive token failed", "error": type(e).__name__}))
            raise HTTPException(503, "The app could not get Drive access for Microsoft sign-ins. Tell the team.")
    if s.get("exp", 0) - 60 > time.time():
        return s, s["at"]
    if not s.get("rt"):
        raise HTTPException(401, "Session expired; sign in again")
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
            "refresh_token": s["rt"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        raise HTTPException(401, "Session expired; sign in again")
    t = r.json()
    s.update(at=t["access_token"], exp=time.time() + t.get("expires_in", 3600))
    resp_cookies["session"] = s
    return s, s["at"]


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if path.startswith("/auth/") or path == "/healthz":
        return await call_next(request)
    if not _read_session(request):
        # a known route keeps its name (e.g. drive.view, denied); anything else is a page that needs a sign-in
        _note(request, result="denied", **({} if audit.action_for(request.method, path)[0] != "other"
                                            else {"action": "auth.required"}))
        if path.startswith("/api/"):
            return JSONResponse({"error": "Sign in required"}, status_code=401)
        return RedirectResponse("/auth/login?next=" + urllib.parse.quote(path))
    refused = await _role_refusal(request, path)
    if refused is not None:
        return refused
    resp = await call_next(request)
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


# ---------- roles (G1b, three roles since 9 Dec): what each signed-in person may see and do; see backend/app/access.py ----------

ROLE_NONE = "You're signed in, but you don't have a role in this app yet. Ask an administrator to add you."
ROLE_NO_SCREEN = "Your role doesn't include this screen."
ROLE_VIEW_ONLY = "Your role is view only: changing inputs and downloading your own case is for super users and administrators."
ROLE_NO_FILE = "Your role doesn't include this file: files tied to no project are for administrators only."
_ROLES: dict = {}  # email -> (time, Grants); Google sign-ins only
_ANY = "*"  # any role will do
# API route -> the screen whose rule applies (_ANY: any role). A route not listed is for administrators only.
API_SCREEN = [
    (re.compile(r"/api/(me|projects|inference/status)"), _ANY),
    (re.compile(r"/api/compliance/(status|preview)"), "Settings"),  # the project settings panel on Settings
    (re.compile(r"/api/drive/files"), "Templates"),  # browsing the folder tree: the team's own tool
    (re.compile(r"/api/drive/files/[^/]+(/content|/table)?"), "Documents"),
    (re.compile(r"/api/workbook/[^/]+(/open)?"), "Financials"),
    (re.compile(r"/api/(sources|source)"), "?screen"),  # the screen named in the request
    (re.compile(r"/api/repository(/summary)?"), "Repository"),
    (re.compile(r"/api/export/model"), "Dashboard"),
    (re.compile(r"/api/export/scenario"), "Scenarios"),  # a fixed case as an Excel model
    (re.compile(r"/api/drive/upload"), "Approvals"),  # adding files: the team only
]


def _roles_on() -> bool:
    return bool(access._settings()[1])


async def _grants(s: dict) -> access.Grants:
    """The person's roles. Microsoft: the app roles in the signed sign-in token. Google: the role groups,
    looked up through the app's reader account and kept for 5 minutes."""
    if s.get("prov") == "ms":
        return access.from_ms_roles(s.get("roles") or [])
    email = (s.get("email") or "").lower()
    hit = _ROLES.get(email)
    if hit and time.time() - hit[0] < ROLE_TTL:
        return hit[1]
    try:
        at = await asyncio.to_thread(appdrive.token, AUDIT_READER_SA, appdrive.AUDIT_READ)
    except Exception as e:
        print(json.dumps({"severity": "ERROR", "message": "role lookup token failed", "error": type(e).__name__}))
        raise HTTPException(503, "The app could not check your role. Tell the team.")
    try:
        g = await access.from_google(email, lambda group, who: _in_group(at, group, who, "role group", missing_ok=True))
    except access.NoRoleGroup:
        raise HTTPException(503, "The app could not find any role group. Tell the team.")
    _ROLES[email] = (time.time(), g)
    return g


async def _auditor(s: dict) -> bool:
    """Is this person an auditor (G1a)? Only asked when Settings would otherwise be refused."""
    if s.get("prov") == "ms":
        return AUDIT_ROLE in (s.get("roles") or [])
    if not (AUDIT_GROUP and AUDIT_READER_SA):
        return False
    try:
        at = await asyncio.to_thread(appdrive.token, AUDIT_READER_SA, appdrive.AUDIT_READ)
        return await _is_auditor(at, (s.get("email") or "").lower())
    except Exception:
        return False


def _page_screen(path: str) -> tuple[str, str | None]:
    """(screen, deal) for a page of the site. Anything that isn't a screen page (index, assets): any role."""
    parts = [p for p in path.strip("/").split("/") if p]
    if not parts or not parts[-1].endswith(".html") or parts[-1] == "index.html":
        return _ANY, None
    name = parts[-1][: -len(".html")]
    if len(parts) == 2 and parts[0] in catalog.PROJECTS:  # a project pack, e.g. /intermission/Main.html
        return name, parts[0]
    return name, catalog.project_for_screen(name)


def _api_screen(request: Request, path: str) -> str:
    for pattern, screen in API_SCREEN:
        if pattern.fullmatch(path):
            return request.query_params.get("screen") or "Main" if screen == "?screen" else screen
    return ""  # no rule: administrators only


async def _role_refusal(request: Request, path: str) -> Response | None:
    """None if the signed-in person's role allows this request; otherwise the refusal (403), noted in the audit
    line as denied. The audit log keeps its own check (Auditor), so it is not gated here."""
    if not _roles_on() or path == "/api/audit":
        return None
    s = _read_session(request) or {}
    try:
        g = await _grants(s)
    except HTTPException as e:
        _note(request, result="error")
        return JSONResponse({"error": e.detail}, status_code=e.status_code)
    request.state.grants = g
    if path.startswith("/api/"):
        screen, deal = _api_screen(request, path), "any"
    else:
        screen, deal = _page_screen(path)
    ok = g.any if screen == _ANY else access.can_view(g, screen, deal or "any")
    if not ok and screen == "Settings" and await _auditor(s):  # the audit log panel lives on Settings
        ok = True
    if ok and path == "/api/export/model" and not g.can_model:  # the reader's own case: modeling, not viewing
        _note(request, result="denied")
        return JSONResponse({"error": ROLE_VIEW_ONLY}, status_code=403)
    if ok:
        return None
    _note(request, result="denied")
    msg = ROLE_NONE if not g.any else ROLE_NO_SCREEN
    if path.startswith("/api/"):
        return JSONResponse({"error": msg}, status_code=403)
    return Response(_refusal_page(s.get("email") or "", msg), status_code=403, media_type="text/html")


def _refusal_page(email: str, msg: str) -> str:
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return ("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><title>Not available</title>"
            "<body style=\"font-family: system-ui, sans-serif; max-width: 560px; margin: 80px auto; padding: 0 20px; color: #101828\">"
            f"<h1 style=\"font-size: 22px\">Not available</h1><p>{esc(msg)}</p>"
            f"<p style=\"color: #475467\">Signed in as {esc(email)}</p>"
            "<p><a href=\"/Main.html\">Deal overview</a> · <a href=\"/auth/logout\">Sign out</a></p></body></html>")


# ---------- audit log (G1a): one line per request; see backend/app/audit.py ----------

def _note(request: Request, **fields) -> None:
    """Add details (file, deal, result...) to this request's audit line. Only audit.FIELDS ever reach it."""
    note = getattr(request.state, "audit", None)
    if isinstance(note, dict):
        note.update(fields)


def _note_file(request: Request, file_id: str | None, name: str | None) -> None:
    """Call only once the file is known to sit inside the project folder: names are logged for those files only.
    Also the role check for opening a file (G1b): a file tied to no deal is for administrators only."""
    deal = catalog.project_of(name or "") if name else None
    _note(request, file_id=file_id, file_name=name, deal=deal)
    g = getattr(request.state, "grants", None)
    if g is not None and not access.can_open_file(g, deal):
        _note(request, result="denied")
        raise HTTPException(403, ROLE_NO_FILE)


@app.middleware("http")
async def audit_hook(request: Request, call_next):
    """Every request writes one audit line, including requests require_login refuses: this middleware is declared
    after require_login, so it runs outside it. Unknown routes are logged as 'other'. The one exception: a
    page or asset of the site, or a health check, that was served normally (it touches no deal data); refused or
    failed ones are still logged."""
    note: dict = {}
    request.state.audit = note
    status = 500
    try:
        resp = await call_next(request)
        status = resp.status_code
        return resp
    finally:
        _write_audit(request, note, status)


def _write_audit(request: Request, note: dict, status: int) -> None:
    try:
        endpoint = request.scope.get("endpoint")
        if status < 400 and endpoint in (site, healthz, signed_out):  # plain pages: nothing worth a line
            return
        action, file_id = audit.action_for(request.method, request.url.path)
        if endpoint is site:
            action = "page.view"  # only failed page loads get here, e.g. a missing page
        s = _read_session(request) or {}
        audit.log(action=note.get("action", action), result=note.get("result") or audit.result_for(status),
                  http_status=status, user=note.get("user") or s.get("email"), deal=note.get("deal"),
                  file_id=note.get("file_id", file_id), file_name=note.get("file_name"), ai=note.get("ai"),
                  **audit.request_fields(request.headers, request.client))
    except Exception as e:  # never break a request over its audit line; say so in the error log instead
        print(json.dumps({"severity": "ERROR", "message": "audit line not written", "error": type(e).__name__}),
              file=sys.stderr)


# ---------- sign-in ----------

@app.get("/healthz")
async def healthz():
    return {"ok": True}


def _page(heading: str, buttons: str) -> Response:
    """A small centered sign-in page. Inline styles and the screens' palette; no scripts, fonts or images from elsewhere."""
    return Response(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Diligence Workspace</title></head>'
        '<body style="margin: 0; min-height: 100vh; background: #F6F7F9; color: #101828; '
        'font-family: Inter, system-ui, sans-serif; font-size: 14px; display: flex; align-items: center; justify-content: center">'
        '<main style="width: 320px; max-width: 90vw; background: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 12px; '
        'padding: 32px 28px; box-sizing: border-box; display: flex; flex-direction: column; gap: 14px">'
        '<div style="font-weight: 700; font-size: 18px; text-align: center">Diligence Workspace</div>'
        f'<div style="color: #475467; text-align: center; margin-bottom: 6px">{heading}</div>'
        f'{buttons}</main></body></html>', media_type="text/html")


@app.get("/auth/login")
async def login(next: str = "/", provider: str = ""):
    safe = next if next.startswith("/") and not next.startswith("//") else "/"
    if msauth.enabled() and provider not in ("google", "microsoft"):
        q = urllib.parse.quote(safe)
        btn = ("display: block; padding: 12px 16px; border-radius: 8px; background: #101828; color: #FFFFFF; "
               "text-decoration: none; font-weight: 600; text-align: center")
        return _page("Sign in to continue",
                     f'<a href="/auth/login?provider=google&amp;next={q}" style="{btn}">Sign in with Google</a>'
                     f'<a href="/auth/microsoft/login?next={q}" style="{btn}">Sign in with Microsoft</a>')
    if not (CLIENT_ID and CLIENT_SECRET and FERNET and PUBLIC_URL):
        return Response("Sign-in is not configured yet (OAuth client, secrets or PUBLIC_URL missing).", status_code=503)
    state = secrets.token_urlsafe(24)
    q = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "redirect_uri": PUBLIC_URL + "/auth/callback", "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent", "state": state, "include_granted_scopes": "true"})
    resp = RedirectResponse("https://accounts.google.com/o/oauth2/v2/auth?" + q)
    safe_next = next if next.startswith("/") and not next.startswith("//") else "/"
    resp.set_cookie("mna_oauth", FERNET.encrypt(json.dumps({"state": state, "next": safe_next}).encode()).decode(),
                    max_age=600, httponly=True, secure=True, samesite="lax")
    return resp


@app.get("/auth/callback")
async def callback(request: Request, code: str = "", state: str = "", error: str = ""):
    try:
        pending = json.loads(FERNET.decrypt(request.cookies.get("mna_oauth", "").encode(), ttl=600))
    except (InvalidToken, ValueError, AttributeError):
        return Response("Sign-in expired. Go back and try again.", status_code=400)
    if error or not code or state != pending["state"]:
        return Response("Sign-in was cancelled or failed.", status_code=400)
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "code": code,
            "redirect_uri": PUBLIC_URL + "/auth/callback", "grant_type": "authorization_code"})
    if r.status_code != 200:
        try:
            err = r.json()
        except ValueError:
            err = {}
        code_ = err.get("error", f"http_{r.status_code}")
        print(json.dumps({"severity": "ERROR", "message": "token exchange failed", "error": code_,
                          "error_description": err.get("error_description", "")}))
        hint = {"invalid_client": "The client secret in Secret Manager does not match this OAuth client.",
                "redirect_uri_mismatch": "The redirect URI on the OAuth client does not match this app's address.",
                "invalid_grant": "The sign-in code expired or was reused. Try signing in again."}.get(code_, "")
        return Response(f"Sign-in failed at Google ({code_}). {hint}", status_code=400)
    t = r.json()
    if "https://www.googleapis.com/auth/drive" not in (t.get("scope") or "").split():
        print(json.dumps({"severity": "WARNING", "message": "sign-in without Drive scope", "granted": t.get("scope", "")}))
        _note(request, action="auth.denied")  # refused before the address is checked, so no user
        return Response("Google signed you in but did not give this app access to Google Drive, which every screen needs. "
                        "Go to /auth/login and, on Google's screen, allow Google Drive.", status_code=403)
    info = id_token.verify_oauth2_token(t["id_token"], google_requests.Request(), CLIENT_ID)
    email = (info.get("email") or "").lower()
    if not info.get("email_verified") or email not in ALLOWED:
        _note(request, action="auth.denied", user=email or None)
        return Response(f"{email or 'This account'} is not on the project team list.", status_code=403)
    _note(request, user=email)
    resp = RedirectResponse(pending["next"])
    _write_session(resp, {"email": email, "at": t["access_token"], "rt": t.get("refresh_token"),
                          "exp": time.time() + t.get("expires_in", 3600)})
    resp.delete_cookie("mna_oauth")
    return resp


@app.get("/auth/microsoft/login")
async def ms_login(next: str = "/"):
    if not (msauth.enabled() and FERNET and PUBLIC_URL and APP_DRIVE_SA):
        return Response("Sign-in with Microsoft is not set up yet.", status_code=503)
    state, nonce, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(24), secrets.token_urlsafe(48)
    resp = RedirectResponse(msauth.authorize_url(PUBLIC_URL + "/auth/microsoft/callback", state, nonce, msauth.challenge(verifier)))
    safe_next = next if next.startswith("/") and not next.startswith("//") else "/"
    resp.set_cookie("mna_ms", FERNET.encrypt(json.dumps({"state": state, "nonce": nonce, "verifier": verifier,
                                                          "next": safe_next}).encode()).decode(),
                    max_age=600, httponly=True, secure=True, samesite="lax")
    return resp


@app.get("/auth/microsoft/callback")
async def ms_callback(request: Request, code: str = "", state: str = "", error: str = ""):
    try:
        pending = json.loads(FERNET.decrypt(request.cookies.get("mna_ms", "").encode(), ttl=600))
    except (InvalidToken, ValueError, AttributeError):
        return Response("Sign-in expired. Go back and try again.", status_code=400)
    if error or not code or not secrets.compare_digest(state, pending["state"]):
        return Response("Sign-in was cancelled or failed.", status_code=400)
    r = await msauth.exchange_code(code, PUBLIC_URL + "/auth/microsoft/callback", pending["verifier"])
    if r.status_code != 200:
        try:
            err = r.json()
        except ValueError:
            err = {}
        print(json.dumps({"severity": "ERROR", "message": "microsoft token exchange failed",
                          "error": err.get("error", f"http_{r.status_code}"),
                          "error_codes": err.get("error_codes", [])}))
        hint = {"invalid_client": "The client secret in Secret Manager does not match the Entra app.",
                "invalid_grant": "The sign-in code expired or was reused. Try signing in again.",
                "unauthorized_client": "The Entra app is not set up for this kind of sign-in."}.get(err.get("error", ""), "")
        return Response(f"Sign-in failed at Microsoft ({err.get('error', r.status_code)}). {hint}", status_code=400)
    raw = r.json().get("id_token", "")
    try:
        try:
            info = msauth.validate_id_token(raw, await msauth.signing_keys(), client_id=msauth.CLIENT_ID,
                                            nonce=pending["nonce"], tenants=msauth.TENANTS, emails=msauth.EMAILS)
        except msauth.MsAuthError as e:
            if e.code != "unknown_key":
                raise
            info = msauth.validate_id_token(raw, await msauth.signing_keys(force=True), client_id=msauth.CLIENT_ID,
                                            nonce=pending["nonce"], tenants=msauth.TENANTS, emails=msauth.EMAILS)
    except msauth.MsAuthError as e:
        print(json.dumps({"severity": "WARNING", "message": "microsoft sign-in refused", "reason": e.code}))
        _note(request, action="auth.denied")  # the token failed its checks, so its address isn't trusted
        return Response(str(e), status_code=403)
    _note(request, user=info["email"])
    resp = RedirectResponse(pending["next"])
    _write_session(resp, {"email": info["email"], "prov": "ms", "tid": info["tid"],
                          "roles": info.get("roles", []), "signed": time.time()})
    resp.delete_cookie("mna_ms")
    return resp


@app.get("/auth/logout")
async def logout():
    resp = RedirectResponse("/auth/signed-out")
    resp.delete_cookie(COOKIE)
    return resp


@app.get("/auth/signed-out")
async def signed_out():
    return _page("Signed out",
                 '<a href="/auth/login" style="display: block; padding: 12px 16px; border-radius: 8px; background: #101828; '
                 'color: #FFFFFF; text-decoration: none; font-weight: 600; text-align: center">Sign in again</a>')


# ---------- Drive API (acts as the signed-in user) ----------

async def _drive(at: str, method: str, url: str, **kw) -> httpx.Response:
    async with httpx.AsyncClient(timeout=60) as c:
        return await c.request(method, url, headers={"Authorization": "Bearer " + at}, **kw)


DRIVE_HINTS = {  # Google's error reason -> what the person can do about it
    "insufficientPermissions": "Google did not give this app Drive access. Sign out, sign in again and allow Google Drive.",
    "ACCESS_TOKEN_SCOPE_INSUFFICIENT": "Google did not give this app Drive access. Sign out, sign in again and allow Google Drive.",
    "domainPolicy": "Your organization's Google settings block this app from Drive. Your Google Workspace admin can allow it.",
    "appNotAuthorizedToFile": "This app is not allowed to open this file with your account.",
    "cannotDownloadFile": "Downloading this file is turned off for your access level.",
    "cannotExportFile": "Exporting this file is turned off for your access level.",
    "exportSizeLimitExceeded": "The file is too large for Google to export.",
    "notFound": "Drive could not find the file with your account's access.",
    "rateLimitExceeded": "Google is rate-limiting requests. Wait a minute and try again.",
    "userRateLimitExceeded": "Google is rate-limiting requests. Wait a minute and try again.",
}


def _drive_error(r: httpx.Response, step: str) -> HTTPException:
    """An HTTPException that carries Google's own reason, so a failure can be diagnosed from the page.
    Logs the reason (never tokens or file contents)."""
    reason, message = "", ""
    try:
        err = r.json().get("error", {})
        errs = err.get("errors") or [{}]
        reason = errs[0].get("reason") or err.get("status") or ""
        for d in err.get("details") or []:
            reason = d.get("reason") or reason
        message = (err.get("message") or "")[:300]
    except (ValueError, AttributeError):
        pass
    print(json.dumps({"severity": "WARNING", "message": "drive call failed", "step": step,
                      "status": r.status_code, "reason": reason, "google_message": message}))
    detail = f"Drive error at {step}: {r.status_code} {reason or 'unknown reason'}."
    if DRIVE_HINTS.get(reason):
        detail += " " + DRIVE_HINTS[reason]
    if message:
        detail += f" Google says: {message}"
    return HTTPException(r.status_code, detail)


async def _inside_project(at: str, file_id: str) -> bool:
    """True if file_id is the project folder or sits anywhere below it."""
    seen = 0
    cur = file_id
    while cur and seen < 12:
        if cur == ROOT:
            return True
        r = await _drive(at, "GET", f"{DRIVE}/files/{cur}", params={"fields": "parents", "supportsAllDrives": "true"})
        if r.status_code != 200:
            return False
        parents = r.json().get("parents") or []
        cur = parents[0] if parents else None
        seen += 1
    return False


def _finish(resp: Response, cookies: dict) -> Response:
    if cookies.get("session"):
        _write_session(resp, cookies["session"])
    return resp


@app.get("/api/me")
async def me(request: Request):
    s = _read_session(request)
    g = getattr(request.state, "grants", None)  # set by the role check; none when roles are off (then nothing is locked)
    return {"email": s["email"], "uploadFolderId": UPLOAD_FOLDER, "rootFolderId": ROOT,
            "role": g.name if g else "", "canModel": g.can_model if g else True}


MS_NO_BROWSE = "Microsoft sign-ins see the data connected to the app, not the shared drive folders."


async def _ms_connected_only(s: dict, at: str, file_id: str) -> None:
    """Microsoft sessions read through the app's own Drive identity, which can see the whole shared drive.
    So they may open only files the catalog ties to a screen (the app's connected data), never browse the tree."""
    if s.get("prov") != "ms":
        return
    if file_id not in {e["id"] for e in await _catalog(at, _who(s))}:
        raise HTTPException(403, MS_NO_BROWSE)


def _file_link(s: dict, file_id: str, google_link: str) -> str:
    """Where a source-file link goes. Google sign-ins open the file in Google (their own access decides).
    Microsoft sign-ins have no Google access, so the link downloads the file through the app instead."""
    return f"/api/drive/files/{file_id}/content" if s.get("prov") == "ms" else google_link

@app.get("/api/drive/files")
async def list_files(request: Request, folder: str = "", q: str = ""):
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    if s.get("prov") == "ms":
        raise HTTPException(403, MS_NO_BROWSE)
    folder = folder or ROOT
    _note(request, file_id=folder)
    if not await _inside_project(at, folder):
        raise HTTPException(403, "Outside the project folder")
    query = f"'{folder}' in parents and trashed = false"
    if q:
        query += " and name contains '" + q.replace("\\", "\\\\").replace("'", "\\'") + "'"
    r = await _drive(at, "GET", f"{DRIVE}/files", params={
        "q": query, "orderBy": "folder,name", "pageSize": 200,
        "fields": "files(id,name,mimeType,modifiedTime,size,webViewLink,lastModifyingUser(displayName))",
        "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"})
    if r.status_code != 200:
        raise _drive_error(r, "list folder")
    return _finish(JSONResponse({"folder": folder, "files": r.json().get("files", [])}), cookies)


@app.get("/api/drive/files/{file_id}")
async def get_file(request: Request, file_id: str):
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    await _ms_connected_only(s, at, file_id)
    if not await _inside_project(at, file_id):
        raise HTTPException(403, "Outside the project folder")
    r = await _drive(at, "GET", f"{DRIVE}/files/{file_id}", params={
        "fields": "id,name,mimeType,modifiedTime,size,webViewLink,parents,lastModifyingUser(displayName)",
        "supportsAllDrives": "true"})
    if r.status_code != 200:
        raise _drive_error(r, "file details")
    _note_file(request, file_id, r.json().get("name"))
    return _finish(JSONResponse(r.json()), cookies)


@app.get("/api/drive/files/{file_id}/content")
async def download(request: Request, file_id: str):
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    await _ms_connected_only(s, at, file_id)
    if not await _inside_project(at, file_id):
        raise HTTPException(403, "Outside the project folder")
    meta = (await _drive(at, "GET", f"{DRIVE}/files/{file_id}", params={"fields": "name,mimeType", "supportsAllDrives": "true"})).json()
    _note_file(request, file_id, meta.get("name"))
    mime = meta.get("mimeType", "")
    if mime in EXPORT_AS:
        url, params, name = f"{DRIVE}/files/{file_id}/export", {"mimeType": EXPORT_AS[mime]}, meta["name"] + EXPORT_EXT[EXPORT_AS[mime]]
    elif mime.startswith("application/vnd.google-apps."):
        raise HTTPException(415, "This Google file type cannot be downloaded")
    else:
        url, params, name = f"{DRIVE}/files/{file_id}", {"alt": "media", "supportsAllDrives": "true"}, meta["name"]
    r = await _drive(at, "GET", url, params=params)
    if r.status_code != 200:
        raise _drive_error(r, "download")
    resp = Response(r.content, media_type=r.headers.get("content-type", "application/octet-stream"),
                    headers={"Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(name)})
    return _finish(resp, cookies)


def _who(s: dict) -> str:
    """Cache key for a person. Microsoft sign-ins read as the app, Google ones as the person, so keep them apart."""
    return ("ms:" if s.get("prov") == "ms" else "") + s["email"]


DATA_FOLDER = os.environ.get("DATA_FOLDER_ID", "15QTRAWwliSSeXb7VQP4elNnptK6cWgar")  # 02_Data_and_Models
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
SHEET = "application/vnd.google-apps.spreadsheet"


def _book(kind: str, project: str) -> tuple[str, str]:
    """(deal, file-name prefix) of a named workpaper, from projects.json: the deal's own workbooks, then the shared templates.
    Any deal works the same way; with no deal named, the top-level screens' deal."""
    key = project if project in catalog.PROJECTS else catalog.DEFAULT_PROJECT
    prefix = catalog.PROJECTS[key]["workbooks"].get(kind) or catalog.REGISTRY.get("templates", {}).get(kind)
    if not prefix:
        raise HTTPException(404, "Unknown workbook")
    return key, prefix


def _may_open(request: Request, key: str, kind: str):
    g = getattr(request.state, "grants", None)
    if g is not None and kind not in catalog.REGISTRY.get("templates", {}) and not access.can_open_file(g, key):
        raise HTTPException(403, ROLE_NO_FILE)


@app.get("/api/workbook/{kind}/open")
async def workbook_open(request: Request, kind: str, project: str = ""):
    """Open the newest version of a deal's named workpaper (Google Sheet, or an Excel file in Drive's viewer) in a new tab."""
    key, prefix = _book(kind, project)
    _may_open(request, key, kind)
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    f = await _newest(at, prefix)
    _note(request, file_id=f["id"] if f else None)
    if not f or not await _inside_project(at, f["id"]):
        raise HTTPException(404, "Workbook not found in 02_Data_and_Models")
    _note_file(request, f["id"], f["name"])
    if s.get("prov") == "ms":  # no Google access: hand over the Excel copy instead
        return _finish(RedirectResponse(f"/api/workbook/{kind}" + (f"?project={key}" if project else "")), cookies)
    return _finish(RedirectResponse(f["webViewLink"]), cookies)


@app.get("/api/workbook/{kind}")
async def workbook(request: Request, kind: str, project: str = ""):
    """Read-only: the newest version of a deal's named workpaper as an Excel file (a Google Sheet is exported, an .xlsx sent as is)."""
    key, prefix = _book(kind, project)
    _may_open(request, key, kind)
    cookies: dict = {}
    _, at = await _access_token(request, cookies)
    newest = await _newest(at, prefix)
    if not newest:
        raise HTTPException(404, "Workbook not found in 02_Data_and_Models")
    _note(request, file_id=newest["id"])
    if not await _inside_project(at, newest["id"]):
        raise HTTPException(403, "Outside the project folder")
    _note_file(request, newest["id"], newest["name"])
    if newest.get("mimeType") == SHEET:
        e = await _drive(at, "GET", f"{DRIVE}/files/{newest['id']}/export", params={"mimeType": XLSX})
        name = newest["name"] + ".xlsx"
    else:
        e = await _drive(at, "GET", f"{DRIVE}/files/{newest['id']}", params={"alt": "media", "supportsAllDrives": "true"})
        name = newest["name"] if newest["name"].lower().endswith(".xlsx") else newest["name"] + ".xlsx"
    if e.status_code != 200:
        raise _drive_error(e, "export workbook")
    return _finish(Response(e.content, media_type=XLSX, headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(name)}), cookies)


async def _newest(at: str, prefix: str):
    """Newest workbook (Google Sheet or .xlsx) in 02_Data_and_Models whose name starts with prefix:
    (id, name, mimeType, modifiedTime, webViewLink). Highest vNN wins."""
    q = (f"'{DATA_FOLDER}' in parents and trashed = false and name contains '{prefix}' "
         f"and (mimeType = '{SHEET}' or mimeType = '{XLSX}')")
    r = await _drive(at, "GET", f"{DRIVE}/files", params={
        "q": q, "fields": "files(id,name,mimeType,modifiedTime,webViewLink)", "pageSize": "50", "supportsAllDrives": "true",
        "includeItemsFromAllDrives": "true", "corpora": "allDrives"})
    if r.status_code != 200:
        return None
    files = [f for f in r.json().get("files", []) if f["name"].startswith(prefix)]
    return max(files, key=lambda f: f["name"].rsplit("_v", 1)[-1].split(".")[0]) if files else None


# ---------- source catalog: which files belong to which deal and screen (read-only) ----------

_CATALOG: dict = {}  # email -> (time, entries); each person sees only what their own Drive access allows
CATALOG_TTL = 300
FILE_FIELDS = "files(id,name,mimeType,modifiedTime,webViewLink,description,lastModifyingUser(displayName)),nextPageToken"


async def _catalog(at: str, email: str, fresh: bool = False) -> list:
    """Every deal file under the project folder, classified by catalog.classify. Walks the folder tree from ROOT,
    so nothing outside the project is ever listed; legacy and archive folders are skipped."""
    hit = _CATALOG.get(email)
    if hit and not fresh and time.time() - hit[0] < CATALOG_TTL:
        return hit[1]
    entries, queue, seen = [], [(ROOT, "")], set()
    while queue and len(seen) < 80:
        folder, path = queue.pop(0)
        if folder in seen:
            continue
        seen.add(folder)
        token = ""
        while True:
            params = {"q": f"'{folder}' in parents and trashed = false", "fields": FILE_FIELDS, "pageSize": "200",
                      "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
            if token:
                params["pageToken"] = token
            r = await _drive(at, "GET", f"{DRIVE}/files", params=params)
            if r.status_code != 200:
                break
            body = r.json()
            for f in body.get("files", []):
                if f["mimeType"] == catalog.FOLDER:
                    if not catalog.skip_folder(f["name"]) and path.count("/") < 4:
                        queue.append((f["id"], f"{path}/{f['name']}"))
                    continue
                e = catalog.classify(dict(f, _folder=path or "/"))
                if e:
                    entries.append(e)
            token = body.get("nextPageToken", "")
            if not token:
                break
    _CATALOG[email] = (time.time(), entries)
    return entries


@app.get("/api/projects")
async def list_projects(request: Request):
    """Every deal found in the project folder (known or new), with a file count."""
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    return _finish(JSONResponse({"projects": catalog.projects(await _catalog(at, _who(s)))}), cookies)


@app.get("/api/sources")
async def screen_sources(request: Request, screen: str, project: str = "", old: int = 0, fresh: int = 0):
    """Files tied to one screen of one deal, newest first. A file added to the Drive shows up within five minutes
    (or at once with fresh=1); its name, or a `project: ...; screens: ...` line in its Drive description, places it."""
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    key = catalog.project_for_screen(screen, project)
    entries = await _catalog(at, _who(s), bool(fresh))
    rows = catalog.for_screen(entries, screen, key, include_old=bool(old))
    g = getattr(request.state, "grants", None)
    if g is not None:  # files tied to no deal are for administrators only (G1b)
        rows = [e for e in rows if access.can_open_file(g, e.get("project"))]
    out = [{k: e[k] for k in ("id", "name", "mimeType", "modifiedTime", "webViewLink", "editor", "folder",
                              "screens", "version", "workbook", "superseded") if k in e} for e in rows]
    for o in out:
        o["webViewLink"] = _file_link(s, o["id"], o.get("webViewLink", ""))
    name = catalog.PROJECTS.get(key, {}).get("name") or f"Project {key.title()}"
    return _finish(JSONResponse({"project": key, "projectName": name, "screen": screen, "files": out}), cookies)


_GIDS: dict = {}  # file_id -> (modifiedTime, {sheet title: gid})


async def _gids(at: str, f: dict) -> dict:
    """Tab ids of a Google Sheet, so a match can open at its cell. Read-only Sheets API metadata call."""
    hit = _GIDS.get(f["id"])
    if hit and hit[0] == f["modifiedTime"]:
        return hit[1]
    gids = dict(source_lookup.KNOWN_GIDS.get(f["id"], {}))
    if f["mimeType"] == catalog.SHEET:
        r = await _drive(at, "GET", f"https://sheets.googleapis.com/v4/spreadsheets/{f['id']}",
                         params={"fields": "sheets.properties(sheetId,title)"})
        if r.status_code == 200:
            gids = {sh["properties"]["title"]: sh["properties"]["sheetId"] for sh in r.json().get("sheets", [])}
    _GIDS[f["id"]] = (f["modifiedTime"], gids)
    return gids


@app.get("/api/source")
async def source(request: Request, n: str, screen: str = "", label: str = "", col: str = "", project: str = ""):
    """Read-only: the workpaper cells that hold a number shown on a screen, best match first. Searches the
    workbooks the catalog ties to this screen of this deal, so new workpapers are picked up without code."""
    parsed = source_lookup.parse_display(n)
    if not parsed:
        raise HTTPException(400, "Not a number")
    target, tol, pct = parsed
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    key = catalog.project_for_screen(screen, project)
    model = catalog.PROJECTS.get(key, {}).get("workbooks", {}).get("model")  # the deal's price workbook carries the answers
    books, matches = [], []
    for f in catalog.workbooks_for(await _catalog(at, _who(s)), screen, key):
        books.append(f["name"])
        hit = source_lookup._CACHE.get(f["id"])
        if hit and hit[0] == f["modifiedTime"]:
            index = hit[1]
        else:
            if f["mimeType"] == catalog.SHEET:
                e = await _drive(at, "GET", f"{DRIVE}/files/{f['id']}/export", params={"mimeType": XLSX})
            else:
                e = await _drive(at, "GET", f"{DRIVE}/files/{f['id']}", params={"alt": "media", "supportsAllDrives": "true"})
            if e.status_code != 200:
                continue
            index = source_lookup.cached_index(f["id"], f["modifiedTime"], (lambda b: (lambda: b))(e.content))
        found = source_lookup.rank(index, target, tol, pct, label, col)
        if found:
            gids = await _gids(at, f)
            for c in found:
                matches.append(dict(c, workbook=f["name"],
                                    link=_file_link(s, f["id"], source_lookup.link(f["id"], f["webViewLink"], c["sheet"], c["cell"], gids)),
                                    qa=source_lookup.qa_for(c["sheet"], c["cell"], key) if model and f["name"].startswith(model) else None))
            break  # the first workbook with a match is the source; later ones are fallbacks
    return _finish(JSONResponse({"number": n, "project": key, "books": books, "matches": matches[:3]}), cookies)


_REPO: dict = {}  # file_id -> (modifiedTime, analysis)


async def _repo_analysis(at: str, email: str, fresh: bool = False) -> tuple[dict, dict]:
    """(analysis, workbook entry) for the newest MNA_Data_DealRepository workbook, cached per file version."""
    books = [e for e in catalog.current(await _catalog(at, email, fresh))
             if e["workbook"] and e["series"].endswith("DealRepository")]
    if not books:
        raise HTTPException(404, "No MNA_Data_DealRepository workbook in the project folder")
    f = max(books, key=lambda e: (e["version"], e["mimeType"] == catalog.SHEET))
    hit = _REPO.get(f["id"])
    if not hit or hit[0] != f["modifiedTime"]:
        if f["mimeType"] == catalog.SHEET:
            e = await _drive(at, "GET", f"{DRIVE}/files/{f['id']}/export", params={"mimeType": XLSX})
        else:
            e = await _drive(at, "GET", f"{DRIVE}/files/{f['id']}", params={"alt": "media", "supportsAllDrives": "true"})
        if e.status_code != 200:
            raise _drive_error(e, "export workbook")
        hit = (f["modifiedTime"], repository.analyse(repository.parse(e.content), deals=catalog.PROJECTS, currencies=catalog.CURRENCIES))  # registered deals only
        _REPO[f["id"]] = hit
    return hit[1], f


@app.get("/api/repository")
async def deal_repository(request: Request, fresh: int = 0):
    """Read-only: compares every target with past targets and with its own and other deals' comparables, from the
    newest MNA_Data_DealRepository workbook on the Drive. Findings are leads labelled requires_verification."""
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    analysis, f = await _repo_analysis(at, _who(s), bool(fresh))
    body = dict(analysis, source={"name": f["name"], "link": _file_link(s, f["id"], f["webViewLink"]), "modifiedTime": f["modifiedTime"]})
    return _finish(JSONResponse(body), cookies)


@app.get("/api/inference/status")
async def inference_status(request: Request):
    """Which model provider and region are configured, the jurisdiction that implies, and which deals may use it."""
    return JSONResponse(inference.status())


@app.get("/api/compliance/status")
async def compliance_status(request: Request):
    """Per deal: is AI compliant, what is declared, and what is missing. Computed from the deal settings and the
    app's own configuration; nothing is read from a person or a file."""
    place = inference.status().get("jurisdiction")
    return JSONResponse({"deals": compliance.status_all(place), "inference": inference.status(),
                         "countries": compliance.COUNTRIES, "ruled": list(compliance.RULED),
                         "services": compliance.STORAGE_SERVICES, "tiers": compliance.DATA_TIERS,
                         "file": compliance.FILE, "edit_url": compliance.edit_url(),
                         "terms": compliance.TERMS, "terms_checked": compliance.TERMS_CHECKED})


@app.get("/api/compliance/preview")
async def compliance_preview(request: Request, project: str = "", d: str = ""):
    """What a deal's AI compliance would be with the settings a reader picked on Settings, and the declarations file
    that would make it so. Computes only: nothing is stored or written (the change goes in by pull request until P1)."""
    if project not in compliance.deals():
        raise HTTPException(404, "No such project.")
    try:
        cfg = compliance.clean(json.loads(d or "{}"))
    except ValueError:
        raise HTTPException(400, "The settings could not be read.")
    place = inference.status().get("jurisdiction")
    return JSONResponse({"status": compliance.status(project, place, cfg=cfg),
                         "file_text": compliance.proposed_file(project, cfg),
                         "changed": cfg != compliance.clean(compliance.config(project))})


@app.post("/api/repository/summary")
async def repository_summary(request: Request):
    """A plain-English summary of the repository findings from the configured model, under the residency rules.
    Only computed findings are sent; every sentence must cite them or it is dropped. Off unless configured."""
    cfg = inference.config()
    ai = {"provider": cfg["provider"] or None, "region": cfg["region"] or None, "refused": None}
    _note(request, ai=ai)
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    analysis, _ = await _repo_analysis(at, _who(s))
    try:
        out = await inference.summarise(analysis)
        ai["refused"] = False
    except inference.Refused as e:
        ai["refused"] = True
        _note(request, result="denied")
        return _finish(JSONResponse({"enabled": False, "reason": str(e)}), cookies)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Model provider error ({type(e).__name__})")
    return _finish(JSONResponse(out), cookies)


@app.post("/api/export/model")
async def export_model(request: Request, project: str = ""):
    """The dashboard's current inputs as an Excel model with live formulas (three statements, DCF, LBO), for the deal named
    (default: the top-level screens' deal). Built from the deal's settings in backend/app/deals/<deal>.json. No Drive access;
    the inputs are used to build the file and are not kept or logged."""
    cookies: dict = {}
    await _access_token(request, cookies)
    try:
        inputs = await request.json()
    except ValueError:
        raise HTTPException(400, "Expected JSON")
    if not isinstance(inputs, dict):
        raise HTTPException(400, "Expected a JSON object")
    key = project if project in catalog.PROJECTS else catalog.DEFAULT_PROJECT
    g = getattr(request.state, "grants", None)
    if g is not None and not access.can_view(g, "Dashboard", key):
        raise HTTPException(403, "Your role doesn't include this deal's dashboard.")
    settings = sources.deal(key)
    if "dashboard" in settings:
        try:
            data = export_deal.build(key, inputs)
        except ValueError:
            raise HTTPException(400, "An input is not a number in range")
    elif "model" in settings:
        data = export_xlsx.build(inputs, key)
    else:
        raise HTTPException(404, "This deal has no model settings yet.")
    _note(request, deal=key)
    name = f"{catalog.PROJECTS[key]['name'].replace(' ', '_')}_your_case_model_{time.strftime('%Y-%m-%d')}.xlsx"
    return _finish(Response(data, media_type=XLSX, headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(name)}), cookies)


@app.get("/api/export/scenario")
async def export_scenario(request: Request, project: str = "", case: str = "base"):
    """Read-only: one of a deal's fixed cases (base, bull or bear) as an Excel model with live formulas: three statements,
    DCF and LBO. Built from the deal's settings in backend/app/deals/<deal>.json; it takes nothing from the reader but
    which case. No Drive access."""
    cookies: dict = {}
    await _access_token(request, cookies)
    key = project if project in catalog.PROJECTS else catalog.DEFAULT_PROJECT
    g = getattr(request.state, "grants", None)
    if g is not None and not access.can_view(g, "Scenarios", key):
        raise HTTPException(403, "Your role doesn't include this deal's scenarios.")
    settings = sources.deal(key)
    try:
        if "dashboard" in settings:
            data = export_deal.build(key, {"case": case}, fixed=True)
        elif "model" in settings:
            data = export_xlsx.build_case(case, key)
        else:
            raise HTTPException(404, "This deal has no model settings yet.")
    except KeyError:
        raise HTTPException(404, "This deal has no such case.")
    _note(request, deal=key)
    name = f"{catalog.PROJECTS[key]['name'].replace(' ', '_')}_{case}_case_model_{time.strftime('%Y-%m-%d')}.xlsx"
    return _finish(Response(data, media_type=XLSX, headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(name)}), cookies)


MAX_TABLE_ROWS, MAX_TABLE_COLS = 200, 26


@app.get("/api/drive/files/{file_id}/table")
async def sheet_table(request: Request, file_id: str):
    """Read-only: first tab of a Google Sheet in the project folder, as rows of text."""
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    await _ms_connected_only(s, at, file_id)
    if not await _inside_project(at, file_id):
        raise HTTPException(403, "Outside the project folder")
    meta = (await _drive(at, "GET", f"{DRIVE}/files/{file_id}", params={
        "fields": "name,mimeType,modifiedTime,webViewLink,lastModifyingUser(displayName)",
        "supportsAllDrives": "true"})).json()
    _note_file(request, file_id, meta.get("name"))
    if meta.get("mimeType") != "application/vnd.google-apps.spreadsheet":
        raise HTTPException(415, "Only Google Sheets can be shown as a table")
    r = await _drive(at, "GET", f"{DRIVE}/files/{file_id}/export", params={"mimeType": "text/csv"})
    if r.status_code != 200:
        raise _drive_error(r, "export sheet as table")
    rows = []
    for i, row in enumerate(csv.reader(io.StringIO(r.content.decode("utf-8", "replace")))):
        if i >= MAX_TABLE_ROWS:
            break
        rows.append(row[:MAX_TABLE_COLS])
    while rows and not any(c.strip() for c in rows[-1]):
        rows.pop()
    return _finish(JSONResponse({
        "name": meta.get("name"), "modifiedTime": meta.get("modifiedTime"),
        "modifiedBy": (meta.get("lastModifyingUser") or {}).get("displayName"),
        "webViewLink": meta.get("webViewLink"), "rows": rows,
        "truncated": i >= MAX_TABLE_ROWS if rows else False}), cookies)


@app.post("/api/drive/upload")
async def upload(request: Request, file: UploadFile = File(...)):
    cookies: dict = {}
    s, at = await _access_token(request, cookies)
    if s.get("prov") == "ms":
        raise HTTPException(403, "Uploads need a Google sign-in for now.")
    if not UPLOAD_FOLDER:
        raise HTTPException(503, "Upload folder not configured")
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Files over 25 MB are not accepted")
    meta = {"name": Path(file.filename or "upload").name, "parents": [UPLOAD_FOLDER]}
    boundary = "mna" + secrets.token_hex(8)
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n"
            f"--{boundary}\r\nContent-Type: {file.content_type or 'application/octet-stream'}\r\n\r\n").encode() + data + f"\r\n--{boundary}--".encode()
    r = await _drive(at, "POST", f"{UPLOAD}/files", params={"uploadType": "multipart", "supportsAllDrives": "true", "fields": "id,name,webViewLink"},
                     content=body, headers={"Content-Type": f"multipart/related; boundary={boundary}"})
    if r.status_code not in (200, 201):
        raise _drive_error(r, "upload")
    _note_file(request, r.json().get("id"), r.json().get("name"))
    return _finish(JSONResponse(r.json(), status_code=201), cookies)


# ---------- audit log reader (G1a step 6): read-only ----------

AUDIT_NO_ACCESS = "You don't have access to the audit log. Ask the project owner to add you to the Auditor group."
AUDIT_NO_ACCESS_MS = ("You don't have access to the audit log. Ask your organization's Microsoft admin to give you the "
                      "Auditor role for this app, then sign in again.")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|anonymous")
_DEAL_RE = re.compile(r"[a-z0-9_-]{1,40}")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _audit_filter(user: str, action: str, deal: str, since: str, until: str) -> str:
    """The Logging query. Every value is checked against a strict pattern first, so nothing typed into the
    panel can change the query's meaning."""
    parts = ["jsonPayload.audit=true"]
    if user:
        if not _EMAIL_RE.fullmatch(user):
            raise HTTPException(400, "User must be an email address or 'anonymous'")
        parts.append(f'jsonPayload.user="{user.lower()}"')
    if action:
        if action not in audit.ACTIONS:
            raise HTTPException(400, "Unknown action")
        parts.append(f'jsonPayload.action="{action}"')
    if deal:
        if not _DEAL_RE.fullmatch(deal):
            raise HTTPException(400, "Deal must be a short lowercase name, e.g. thermostat")
        parts.append(f'jsonPayload.deal="{deal}"')
    for op, day in ((">=", since), ("<", until)):
        if day:
            if not _DATE_RE.fullmatch(day):
                raise HTTPException(400, "Dates must look like 2026-12-04")
            parts.append(f'timestamp{op}"{day}T00:00:00Z"')
    if not since:  # the last 7 days unless a start date is given
        parts.append(f'timestamp>="{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 7 * 86400))}"')
    return " AND ".join(parts)


async def _logging_list(at: str, body: dict) -> httpx.Response:
    async with httpx.AsyncClient(timeout=20) as c:
        return await c.post("https://logging.googleapis.com/v2/entries:list", json=body,
                            headers={"Authorization": f"Bearer {at}"})


_group_name: dict = {}


async def _in_group(at: str, group: str, email: str, what: str = "group", missing_ok: bool = False) -> bool | None:
    """True if `email` is a direct member of `group` (Cloud Identity groups API, read-only). Raises 503 when it
    can't tell, so an outage never quietly gives or removes access. With `missing_ok`, a group that is not there
    (Cloud Identity answers 403 or 404 for a group that does not exist) gives None instead of an error: used for the
    role groups, where the new names may not exist yet and the old ones may already be gone."""
    async with httpx.AsyncClient(timeout=20) as c:
        if group not in _group_name:
            r = await c.get("https://cloudidentity.googleapis.com/v1/groups:lookup",
                            params={"groupKey.id": group}, headers={"Authorization": f"Bearer {at}"})
            if r.status_code in (403, 404) and missing_ok:
                return None
            if r.status_code != 200:
                raise HTTPException(503, f"The app could not find the {what} ({r.status_code}). Tell the team.")
            _group_name[group] = r.json()["name"]
        r = await c.get(f"https://cloudidentity.googleapis.com/v1/{_group_name[group]}/memberships:lookup",
                        params={"memberKey.id": email}, headers={"Authorization": f"Bearer {at}"})
    if r.status_code == 200:
        return True
    if r.status_code in (403, 404):
        return False
    raise HTTPException(503, f"The app could not check the {what} ({r.status_code}). Tell the team.")


async def _is_auditor(at: str, email: str) -> bool:
    """True if `email` is a direct member of the auditor group."""
    return await _in_group(at, AUDIT_GROUP, email, "auditor group")


@app.get("/api/audit")
async def audit_log(request: Request, user: str = "", action: str = "", deal: str = "", since: str = "",
                    until: str = "", limit: int = 200):
    """Read-only: the newest audit lines, newest first, for members of the auditor group (Google or Microsoft
    sign-in). Only the audit fields come back; nothing else from the log entry."""
    s = _read_session(request) or {}
    email = (s.get("email") or "").lower()
    ms = s.get("prov") == "ms"
    if ms and not msauth.allowed(email, s.get("tid", "")):
        raise HTTPException(401, "Sign in required")
    if not (AUDIT_LOG_VIEW and AUDIT_READER_SA and (AUDIT_ROLE if ms else AUDIT_GROUP)):
        raise HTTPException(503, "The audit log isn't set up for this copy of the app (AUDIT_* settings are empty).")
    if ms and AUDIT_ROLE not in (s.get("roles") or []):
        raise HTTPException(403, AUDIT_NO_ACCESS_MS)
    if ms and time.time() - float(s.get("signed") or 0) > AUDIT_MS_MAX_AGE:
        return JSONResponse({"error": "For the audit log, sign in again (needed once an hour).",
                             "allow": "/auth/microsoft/login?next=" + urllib.parse.quote("/Settings.html"),
                             "allowText": "Sign in again"}, status_code=403)
    flt = _audit_filter(user.strip(), action.strip(), deal.strip(), since.strip(), until.strip())
    try:
        at = await asyncio.to_thread(appdrive.token, AUDIT_READER_SA, appdrive.AUDIT_READ)
    except Exception as e:
        print(json.dumps({"severity": "ERROR", "message": "audit reader token failed", "error": type(e).__name__}))
        raise HTTPException(503, "The app could not get read access to the audit log. Tell the team.")
    if not ms and (not email or not await _is_auditor(at, email)):
        raise HTTPException(403, AUDIT_NO_ACCESS)
    r = await _logging_list(at, {"resourceNames": [AUDIT_LOG_VIEW], "filter": flt, "orderBy": "timestamp desc",
                                 "pageSize": max(1, min(int(limit), 500))})
    if r.status_code != 200:
        raise HTTPException(502, f"Cloud Logging error ({r.status_code})")
    keep = set(audit.FIELDS) | {"ai"}
    events = []
    for e in r.json().get("entries", []):
        ev = {k: v for k, v in (e.get("jsonPayload") or {}).items() if k in keep}
        # Cloud Logging moves a line's "time" into the entry's own timestamp, so take it from there.
        ev.setdefault("time", str(e.get("timestamp", ""))[:19] + "Z" if e.get("timestamp") else "")
        events.append(ev)
    return JSONResponse({"events": events, "filter": {"user": user, "action": action, "deal": deal,
                                                      "since": since, "until": until}})


# ---------- the prototype site ----------

@app.get("/{path:path}")
async def site(path: str):
    target = (SITE / (path or "index.html")).resolve()
    if SITE.resolve() not in target.parents and target != SITE.resolve() / "index.html":
        raise HTTPException(404)
    if target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        raise HTTPException(404)
    return FileResponse(target)
