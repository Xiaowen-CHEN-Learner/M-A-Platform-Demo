"""Audit log (G1a) tests. Run: python backend/tests/test_audit.py   (or: pytest backend/tests)

Drive, Google sign-in and the model provider are replaced by stand-ins: nothing leaves the machine.
"""
import asyncio, contextlib, io, json, os, sys, time, urllib.parse

from cryptography.fernet import Fernet

os.environ.update({
    "SESSION_KEY": Fernet.generate_key().decode(), "OAUTH_CLIENT_ID": "test-client", "OAUTH_CLIENT_SECRET": "test-secret",
    "PUBLIC_URL": "https://app.test", "ALLOWED_EMAILS": "member@example.com", "ROOT_FOLDER_ID": "ROOT",
    "UPLOAD_FOLDER_ID": "UPLOADS"})
for k in ("INFERENCE_PROVIDER", "INFERENCE_REGION", "INFERENCE_MODEL"):
    os.environ.pop(k, None)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import httpx
from fastapi.testclient import TestClient

from app import audit, main

MEMBER = "member@example.com"
ACCESS, REFRESH, ID_TOKEN = "ya29.ACCESS-SECRET-1", "1//0REFRESH-SECRET-2", "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiIxIn0.SIG-3"
FILE_BODY, CELL, UPLOAD_BODY = b"FILE-CONTENT-4242", "CELL-VALUE-7731", b"UPLOAD-BODY-6060"
PROMPT, ANSWER, INPUT = "PROMPT-SECRET-8080", "ANSWER-TEXT-9919", "INPUT-VALUE-5555"
SHEET = "application/vnd.google-apps.spreadsheet"
FILES = {
    "F1": {"id": "F1", "name": "MNA_Data_ProjectThermostatFinancials_raw_v03_MK", "mimeType": SHEET,
           "webViewLink": "https://docs.google.com/spreadsheets/d/F1", "modifiedTime": "2026-12-01T00:00:00Z"},
    "P1": {"id": "P1", "name": "MNA_Research_ProjectIntermissionNotes_draft_v01_XC.pdf", "mimeType": "application/pdf",
           "webViewLink": "https://drive.google.com/file/d/P1", "modifiedTime": "2026-12-01T00:00:00Z"},
}
SESSION = main.FERNET.encrypt(json.dumps({"email": MEMBER, "at": ACCESS, "rt": REFRESH,
                                          "exp": time.time() + 3600}).encode()).decode()


# ---------- stand-ins ----------

async def fake_drive(at, method, url, **kw):
    params = kw.get("params") or {}
    if method == "POST":
        return httpx.Response(200, json={"id": "NEW1", "name": "MNA_Upload_ProjectThermostatNotes_raw_v01_MK.pdf"})
    if url.endswith("/files"):
        return httpx.Response(200, json={"files": list(FILES.values())})
    fid = url.split("/files/")[1].split("/")[0]
    if url.endswith("/export"):
        if params.get("mimeType") == "text/csv":
            return httpx.Response(200, content=f"Metric,Value\nEBITDA,{CELL}\n".encode())
        return httpx.Response(200, content=FILE_BODY)
    if params.get("alt") == "media":
        return httpx.Response(200, content=FILE_BODY, headers={"content-type": "application/pdf"})
    return httpx.Response(200, json=FILES[fid]) if fid in FILES else httpx.Response(404, json={})


async def fake_inside(at, file_id):
    return file_id != "OUTSIDE"


async def fake_repo(at, email, fresh=False):
    return {"deals": [], "findings": [{"text": PROMPT}]}, {}


class FakeGoogle:
    """Stands in for httpx.AsyncClient in the sign-in token exchange."""
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def post(self, url, data=None):
        return httpx.Response(200, json={"access_token": ACCESS, "refresh_token": REFRESH, "id_token": ID_TOKEN,
                                         "scope": "openid email https://www.googleapis.com/auth/drive",
                                         "expires_in": 3600})


@contextlib.contextmanager
def patched(*triples):
    old = [(o, n, getattr(o, n)) for o, n, _ in triples]
    for o, n, v in triples:
        setattr(o, n, v)
    try:
        yield
    finally:
        for o, n, v in old:
            setattr(o, n, v)


@contextlib.contextmanager
def capture():
    """Collects every audit line written while active, with Drive stood in."""
    lines = []
    with patched((audit, "write", lines.append), (main, "_drive", fake_drive), (main, "_inside_project", fake_inside)):
        yield lines


def client():
    return TestClient(main.app, follow_redirects=False)


def call(method, path, signed_in=True, **kw):
    headers = dict(kw.pop("headers", {}), **({"Cookie": f"{main.COOKIE}={SESSION}"} if signed_in else {}))
    with capture() as lines:
        r = client().request(method, path, headers=headers, **kw)
    assert len(lines) == 1, lines  # one request, one line
    return r, json.loads(lines[0])


def check_line(ev, action, result, user=MEMBER):
    assert ev["audit"] is True and ev["action"] == action and ev["result"] == result and ev["user"] == user, ev
    assert set(ev) <= set(audit.FIELDS) | {"audit", "ai"}, ev
    assert ev["time"].endswith("Z") and ev["request_id"]


def sign_in(email):
    pending = main.FERNET.encrypt(json.dumps({"state": "S1", "next": "/"}).encode()).decode()
    verify = lambda tok, req, cid: {"email": email, "email_verified": True}
    with patched((main.httpx, "AsyncClient", FakeGoogle), (main.id_token, "verify_oauth2_token", verify)):
        return call("GET", "/auth/callback?code=CODE-SECRET&state=S1", signed_in=False,
                    headers={"Cookie": f"mna_oauth={pending}"})


# ---------- the module ----------

def test_event_allow_list():
    ev = audit.event(action="drive.view", result="ok", http_status=200, user="Member@Example.com", file_id="F1",
                     file_name="a.pdf", prompt=PROMPT, answer=ANSWER, cookie=SESSION, token=ACCESS, cells=[CELL],
                     ai={"provider": "x"})
    assert list(ev) == list(audit.FIELDS) + ["audit"]  # extras dropped; 'ai' only on ai.request
    assert ev["user"] == MEMBER and ev["deal"] is None
    blob = json.dumps(ev)
    assert not any(s in blob for s in (PROMPT, ANSWER, SESSION, ACCESS, CELL))
    # values that look like tokens or cookies are replaced; containers never reach a line
    ev = audit.event(action="nonsense", file_name="Bearer " + ACCESS, file_id=SESSION, deal={"x": CELL}, agent="a\nb")
    assert ev["action"] == "other" and ev["file_name"] == ev["file_id"] == "[redacted]" and ev["deal"] is None
    assert ev["agent"] == "a b" and ev["result"] == "error"
    ev = audit.event(action="ai.request", http_status=200, ai={"provider": "anthropic", "region": None, "refused": True,
                                                               "prompt": PROMPT})
    assert ev["ai"] == {"provider": "anthropic", "region": None, "refused": True}


def test_emit_prints_one_json_line():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        audit.log(action="drive.list", http_status=200, user=MEMBER)
    text = out.getvalue()
    assert text.count("\n") == 1 and json.loads(text)["audit"] is True


def test_route_table():
    assert audit.action_for("GET", "/api/drive/files/abc_1-2/content") == ("drive.download", "abc_1-2")
    assert audit.action_for("GET", "/api/drive/files/abc/table") == ("drive.view", "abc")
    assert audit.action_for("GET", "/api/workbook/data-pack") == ("workbook.download", None)
    assert audit.action_for("GET", "/api/workbook/data-pack/open") == ("workbook.open", None)
    assert audit.action_for("POST", "/api/drive/files") == ("other", None)  # method matters
    assert audit.action_for("GET", "/Main.html") == ("other", None)


# ---------- one test per action ----------

def test_auth_signin():
    r, ev = sign_in(MEMBER)
    assert r.status_code == 307
    check_line(ev, "auth.signin", "ok")


def test_auth_denied():
    r, ev = sign_in("outsider@example.org")
    assert r.status_code == 403
    check_line(ev, "auth.denied", "denied", user="outsider@example.org")


def ms_sign_in(refuse=False):
    from app import msauth
    pending = main.FERNET.encrypt(json.dumps({"state": "S1", "nonce": "N1", "verifier": "V1", "next": "/"}).encode()).decode()
    async def exchange(code, redirect_uri, verifier):
        return httpx.Response(200, json={"id_token": ID_TOKEN})
    async def keys(force=False):
        return {"keys": []}
    def validate(raw, jwks, **kw):
        if refuse:
            raise msauth.MsAuthError("email_not_allowed", "This account is not on the list.")
        return {"email": MEMBER, "tid": "T1"}
    with patched((msauth, "exchange_code", exchange), (msauth, "signing_keys", keys),
                 (msauth, "validate_id_token", validate)):
        return call("GET", "/auth/microsoft/callback?code=CODE-SECRET&state=S1", signed_in=False,
                    headers={"Cookie": f"mna_ms={pending}"})


def test_auth_signin_microsoft():
    r, ev = ms_sign_in()
    assert r.status_code == 307
    check_line(ev, "auth.signin", "ok")


def test_auth_denied_microsoft():
    r, ev = ms_sign_in(refuse=True)
    assert r.status_code == 403
    check_line(ev, "auth.denied", "denied", user="anonymous")


def test_auth_signout():
    r, ev = call("GET", "/auth/logout")
    assert r.status_code == 307
    check_line(ev, "auth.signout", "ok")


def test_drive_list():
    r, ev = call("GET", "/api/drive/files", params={"q": PROMPT})
    assert r.status_code == 200
    check_line(ev, "drive.list", "ok")
    assert ev["file_id"] == "ROOT"


def test_drive_view():
    r, ev = call("GET", "/api/drive/files/P1")
    assert r.status_code == 200
    check_line(ev, "drive.view", "ok")
    assert (ev["file_id"], ev["file_name"], ev["deal"]) == ("P1", FILES["P1"]["name"], "intermission")


def test_drive_view_table():
    r, ev = call("GET", "/api/drive/files/F1/table")
    assert r.status_code == 200 and CELL in r.text
    check_line(ev, "drive.view", "ok")
    assert (ev["file_id"], ev["file_name"], ev["deal"]) == ("F1", FILES["F1"]["name"], "thermostat")


def test_drive_download():
    r, ev = call("GET", "/api/drive/files/P1/content")
    assert r.status_code == 200 and r.content == FILE_BODY
    check_line(ev, "drive.download", "ok")
    assert (ev["file_id"], ev["file_name"]) == ("P1", FILES["P1"]["name"])


def test_drive_upload():
    r, ev = call("POST", "/api/drive/upload", files={"file": ("notes.pdf", UPLOAD_BODY, "application/pdf")})
    assert r.status_code == 201
    check_line(ev, "drive.upload", "ok")
    assert ev["file_id"] == "NEW1" and ev["deal"] == "thermostat"


def test_workbook_open():
    r, ev = call("GET", "/api/workbook/data-pack/open")
    assert r.status_code == 307
    check_line(ev, "workbook.open", "ok")
    assert (ev["file_id"], ev["file_name"]) == ("F1", FILES["F1"]["name"])


def test_workbook_download():
    r, ev = call("GET", "/api/workbook/data-pack")
    assert r.status_code == 200
    check_line(ev, "workbook.download", "ok")
    assert ev["file_id"] and ev["file_name"]


def test_no_ip_address_is_kept():
    r, ev = call("GET", "/api/drive/files", headers={"X-Forwarded-For": "1.2.3.4, 203.0.113.7"})
    assert "ip" not in ev and "203.0.113.7" not in json.dumps(ev)


def test_export_model():
    r, ev = call("POST", "/api/export/model", json={"note": INPUT})
    assert r.status_code == 200
    check_line(ev, "export.model", "ok")
    assert ev["deal"] == "thermostat"


def test_ai_request_refused_while_off():
    with patched((main, "_repo_analysis", fake_repo)):
        r, ev = call("POST", "/api/repository/summary", json={"question": PROMPT})
    assert r.status_code == 200 and r.json()["enabled"] is False
    check_line(ev, "ai.request", "denied")
    assert ev["ai"] == {"provider": None, "region": None, "refused": True}


def test_ai_request_allowed_logs_provider_and_region_only():
    async def fake_summarise(analysis, cfg=None, call=None):
        return {"sentences": [{"text": ANSWER, "cites": ["F01"]}]}
    os.environ.update(INFERENCE_PROVIDER="vertex", INFERENCE_REGION="northamerica-northeast1", INFERENCE_MODEL="gemini-2.5-pro")
    try:
        with patched((main, "_repo_analysis", fake_repo), (main.inference, "summarise", fake_summarise)):
            r, ev = call("POST", "/api/repository/summary")
    finally:
        for k in ("INFERENCE_PROVIDER", "INFERENCE_REGION", "INFERENCE_MODEL"):
            os.environ.pop(k, None)
    assert ANSWER in r.text
    check_line(ev, "ai.request", "ok")
    assert ev["ai"] == {"provider": "vertex", "region": "northamerica-northeast1", "refused": False}


# ---------- refusals ----------

def test_outside_project_is_denied():
    r, ev = call("GET", "/api/drive/files/OUTSIDE/content")
    assert r.status_code == 403
    check_line(ev, "drive.download", "denied")
    assert ev["file_id"] == "OUTSIDE" and ev["file_name"] is None  # names only for files inside the project


def test_not_signed_in_is_denied():
    r, ev = call("GET", "/api/drive/files/P1", signed_in=False)
    assert r.status_code == 401
    check_line(ev, "drive.view", "denied", user="anonymous")
    r, ev = call("GET", "/Main.html", signed_in=False)  # page load: redirect to sign-in
    assert r.status_code == 307
    check_line(ev, "auth.required", "denied", user="anonymous")


# ---------- nothing that is content can reach a line ----------

def test_no_content_or_secret_reaches_a_line():
    pending = main.FERNET.encrypt(json.dumps({"state": "S1", "next": "/"}).encode()).decode()
    verify = lambda tok, req, cid: {"email": MEMBER, "email_verified": True}
    async def fake_summarise(analysis, cfg=None, call=None):
        return {"sentences": [{"text": ANSWER}], "findings": {"F01": PROMPT}}
    auth = {"Cookie": f"{main.COOKIE}={SESSION}", "Authorization": "Bearer " + ACCESS, "User-Agent": "test-agent"}
    os.environ.update(INFERENCE_PROVIDER="anthropic", INFERENCE_MODEL="claude-x")
    try:
        with capture() as lines, patched((main.httpx, "AsyncClient", FakeGoogle),
                                         (main.id_token, "verify_oauth2_token", verify),
                                         (main, "_repo_analysis", fake_repo),
                                         (main.inference, "summarise", fake_summarise)):
            c = client()
            c.get("/auth/callback?code=CODE-SECRET&state=S1", headers={"Cookie": f"mna_oauth={pending}"})
            c.get("/api/drive/files", params={"q": PROMPT}, headers=auth)
            c.get("/api/drive/files/F1/table", headers=auth)
            c.get("/api/drive/files/P1/content", headers=auth)
            c.get("/api/workbook/data-pack", headers=auth)
            c.post("/api/drive/upload", headers=auth, files={"file": ("notes.pdf", UPLOAD_BODY, "application/pdf")})
            c.post("/api/export/model", headers=auth, json={"note": INPUT})
            c.post("/api/repository/summary", headers=auth, json={"question": PROMPT})
            c.get("/auth/logout", headers=auth)
    finally:
        for k in ("INFERENCE_PROVIDER", "INFERENCE_MODEL"):
            os.environ.pop(k, None)
    assert len(lines) == 9
    blob = "\n".join(lines)
    forbidden = [ACCESS, REFRESH, ID_TOKEN, SESSION, pending, "CODE-SECRET", PROMPT, ANSWER, INPUT, CELL,
                 FILE_BODY.decode(), UPLOAD_BODY.decode(), "test-secret"]
    assert not [s for s in forbidden if s in blob], [s for s in forbidden if s in blob]
    for line in lines:
        assert set(json.loads(line)) <= set(audit.FIELDS) | {"audit", "ai"}


# ---------- routes outside the Scope table ----------

def test_data_routes_have_names():
    assert audit.action_for("GET", "/api/source")[0] == "drive.view"
    for path in ("/api/sources", "/api/projects", "/api/repository"):
        assert audit.action_for("GET", path)[0] == "drive.list", path
    assert audit.action_for("GET", "/api/me")[0] == "app.session"
    assert audit.action_for("GET", "/api/inference/status")[0] == "ai.status"
    assert audit.action_for("GET", "/auth/login")[0] == "auth.start"
    assert audit.action_for("GET", "/auth/microsoft/login")[0] == "auth.start"


def test_every_named_action_is_in_the_panel_filter():
    import pathlib
    panel = (pathlib.Path(__file__).resolve().parents[1] / "live" / "audit_live.html").read_text(encoding="utf-8")
    for action in audit.ACTIONS:
        assert f'<option value="{action}">' in panel, action


def test_sign_in_start_and_signed_out_page():
    with capture() as lines:
        c = client()
        c.get("/auth/login?provider=google", follow_redirects=False)
        assert c.get("/auth/signed-out").status_code == 200
    assert [json.loads(l)["action"] for l in lines] == ["auth.start"]  # the signed-out page isn't logged


def test_site_files_and_health_check_not_logged_when_served(tmp_path=None):
    import pathlib, tempfile
    site = pathlib.Path(tmp_path or tempfile.mkdtemp())
    (site / "Main.html").write_text("<p>page</p>", encoding="utf-8")
    with capture() as lines, patched((main, "SITE", site)):
        c = client()
        assert c.get("/healthz").status_code == 200
        assert c.get("/Main.html", headers={"Cookie": f"{main.COOKIE}={SESSION}"}).status_code == 200
        assert c.get("/no-such-page.html", headers={"Cookie": f"{main.COOKIE}={SESSION}"}).status_code == 404
    assert len(lines) == 1, lines  # only the failed one
    check_line(json.loads(lines[0]), "page.view", "error")


# ---------- the audit log reader (step 6) ----------

VIEW = "projects/p/locations/northamerica-northeast1/buckets/mna-audit/views/_AllLogs"
READER_TOKEN = "reader-token-xyz"


def session_with(**extra):
    return main.FERNET.encrypt(json.dumps(dict({"email": MEMBER, "at": ACCESS, "rt": REFRESH,
                                                 "exp": time.time() + 3600}, **extra)).encode()).decode()


def read_audit(query="", sess=None, status=200, entries=None, auditors=(MEMBER,)):
    sent, asked = {}, []
    async def fake_list(at, body):
        sent.update(at=at, body=body)
        return httpx.Response(status, json={"entries": entries or []})
    async def fake_member(at, email):
        asked.append((at, email))
        return email in auditors
    with patched((main, "AUDIT_LOG_VIEW", VIEW), (main, "AUDIT_GROUP", "auditor@example.com"),
                 (main, "AUDIT_READER_SA", "reader@sa"), (main, "_logging_list", fake_list),
                 (main, "_is_auditor", fake_member),
                 (main.appdrive, "token", lambda sa, scopes=None: READER_TOKEN)):
        r, ev = call("GET", "/api/audit" + query, signed_in=False,
                     headers={"Cookie": f"{main.COOKIE}={sess or session_with()}"})
    return r, ev, sent, asked


def test_audit_view_reads_for_an_auditor_with_the_reader_account():
    entry = {"jsonPayload": {"audit": True, "time": "2026-12-05T01:00:00Z", "user": MEMBER, "action": "drive.view",
                             "result": "ok", "file_name": "a.pdf", "extra": CELL},
             "httpRequest": {"remoteIp": "203.0.113.7"}, "resource": {"labels": {"x": "y"}}}
    r, ev, sent, asked = read_audit("?user=Member@Example.com&action=drive.view&deal=thermostat&since=2026-12-01",
                                    entries=[entry])
    assert r.status_code == 200
    assert asked == [(READER_TOKEN, MEMBER)]
    assert sent["at"] == READER_TOKEN and sent["body"]["resourceNames"] == [VIEW]
    assert ACCESS not in json.dumps(sent)  # the person's own Google token is never used for the log
    f = sent["body"]["filter"]
    assert 'jsonPayload.user="member@example.com"' in f and 'jsonPayload.action="drive.view"' in f
    assert 'jsonPayload.deal="thermostat"' in f and 'timestamp>="2026-12-01T00:00:00Z"' in f
    assert r.json()["events"] == [{"time": "2026-12-05T01:00:00Z", "user": MEMBER, "action": "drive.view",
                                   "result": "ok", "file_name": "a.pdf"}]  # audit fields only
    assert CELL not in r.text and "203.0.113.7" not in r.text
    check_line(ev, "audit.view", "ok")


def test_audit_view_takes_the_time_from_the_log_entry():
    entry = {"timestamp": "2026-12-05T03:10:11.123456Z", "jsonPayload": {"audit": True, "user": MEMBER,
                                                                         "action": "auth.signin", "result": "ok"}}
    r, ev, sent, asked = read_audit(entries=[entry])
    assert r.json()["events"][0]["time"] == "2026-12-05T03:10:11Z"


def test_audit_view_refuses_someone_outside_the_group():
    r, ev, sent, asked = read_audit(auditors=())
    assert r.status_code == 403 and "Auditor group" in r.json()["detail"]
    assert not sent  # the log was never read
    check_line(ev, "audit.view", "denied")


def ms_session(roles=("Auditor",), signed_ago=60, email="client@contoso.com"):
    return session_with(email=email, prov="ms", tid="T1", roles=list(roles), signed=time.time() - signed_ago)


def test_audit_view_works_for_a_microsoft_auditor_without_the_google_group():
    with patched((main.msauth, "allowed", lambda email, tid: True)):
        r, ev, sent, asked = read_audit(sess=ms_session(), auditors=())
    assert r.status_code == 200 and sent["at"] == READER_TOKEN
    assert not asked  # Microsoft auditors come from the signed role, not the Google group
    check_line(ev, "audit.view", "ok", user="client@contoso.com")


def test_audit_view_refuses_a_microsoft_sign_in_without_the_role():
    with patched((main.msauth, "allowed", lambda email, tid: True)):
        r, ev, sent, asked = read_audit(sess=ms_session(roles=()), auditors=("client@contoso.com",))
    assert r.status_code == 403 and "Microsoft admin" in r.json()["detail"] and not sent
    check_line(ev, "audit.view", "denied", user="client@contoso.com")


def test_audit_view_needs_a_microsoft_sign_in_within_the_hour():
    with patched((main.msauth, "allowed", lambda email, tid: True)):
        r, ev, sent, asked = read_audit(sess=ms_session(signed_ago=3700))
    assert r.status_code == 403 and r.json()["allow"].startswith("/auth/microsoft/login") and not sent


def test_audit_view_refuses_a_microsoft_sign_in_taken_off_the_list():
    with patched((main.msauth, "allowed", lambda email, tid: False)):
        r, ev, sent, asked = read_audit(sess=ms_session())
    assert r.status_code == 401 and not asked and not sent


def test_audit_view_filters_cannot_change_the_query():
    for q in ('?user=x" OR "1"="1', "?action=drive.view OR true", "?deal=a%22b", "?since=2026-12-01T00:00:00Z"):
        r, ev, sent, asked = read_audit(q)
        assert r.status_code == 400 and not sent, q


def test_audit_view_needs_the_settings():
    for name in ("AUDIT_LOG_VIEW", "AUDIT_GROUP", "AUDIT_READER_SA"):
        with patched((main, "AUDIT_LOG_VIEW", VIEW), (main, "AUDIT_GROUP", "g@example.com"),
                     (main, "AUDIT_READER_SA", "reader@sa"), (main, name, "")):
            r, ev = call("GET", "/api/audit", signed_in=False,
                         headers={"Cookie": f"{main.COOKIE}={session_with()}"})
        assert r.status_code == 503, name


def test_sign_in_asks_google_only_for_drive():
    c = client()
    with patched((main, "CLIENT_ID", "cid"), (main, "CLIENT_SECRET", "s"), (main, "PUBLIC_URL", "https://app")):
        loc = urllib.parse.unquote(c.get("/auth/login?provider=google").headers["location"])
    assert "logging" not in loc and "cloud-identity" not in loc


# ---------- a new route is logged by default ----------

def test_new_route_logged_by_default():
    async def brand_new(request: main.Request):
        return {"ok": True}
    main.app.add_api_route("/api/zz-brand-new", brand_new, methods=["GET"])
    route = main.app.router.routes.pop()
    main.app.router.routes.insert(0, route)  # ahead of the site catch-all
    try:
        r, ev = call("GET", "/api/zz-brand-new")
    finally:
        main.app.router.routes.remove(route)
    assert r.status_code == 200
    check_line(ev, "other", "ok")


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
