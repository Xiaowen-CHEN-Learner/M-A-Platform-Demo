"""Microsoft sign-in checks. Run: python backend/tests/test_msauth.py"""
import base64
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import jwt  # noqa: E402
from cryptography.fernet import Fernet  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

os.environ.setdefault("SESSION_KEY", Fernet.generate_key().decode())

from app import main, msauth  # noqa: E402

CID = "00000000-0000-4000-8000-000000000001"
TID = "11111111-2222-3333-4444-555555555555"
OTHER_TID = "99999999-8888-7777-6666-555555555555"
EMAIL = "someone@example.com"
NONCE = "n0nce"

_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_pub = _key.public_key().public_numbers()


def _b64(n: int) -> str:
    return base64.urlsafe_b64encode(n.to_bytes((n.bit_length() + 7) // 8, "big")).rstrip(b"=").decode()


JWKS = {"keys": [{"kty": "RSA", "kid": "k1", "alg": "RS256", "use": "sig", "n": _b64(_pub.n), "e": _b64(_pub.e)}]}


def _token(**over):
    now = int(time.time())
    claims = {"aud": CID, "iss": f"https://login.microsoftonline.com/{TID}/v2.0", "tid": TID, "iat": now,
              "exp": now + 600, "nonce": NONCE, "email": EMAIL, "oid": "oid-1"}
    claims.update(over)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, _key, algorithm="RS256", headers={"kid": "k1"})


def _check(raw, jwks=JWKS, tenants=None, emails=None, nonce=NONCE):
    return msauth.validate_id_token(raw, jwks, client_id=CID, nonce=nonce,
                                    tenants={TID} if tenants is None else tenants,
                                    emails={EMAIL} if emails is None else emails)


def _refused(code, *a, **k):
    try:
        _check(*a, **k)
    except msauth.MsAuthError as e:
        assert e.code == code, (e.code, code)
        return
    raise AssertionError("expected refusal: " + code)


def test_valid_token():
    assert _check(_token()) == {"email": EMAIL, "tid": TID, "oid": "oid-1", "roles": []}


def test_app_roles_come_from_the_signed_token():
    assert _check(_token(roles=["Auditor", 5]))["roles"] == ["Auditor"]


def test_a_role_added_after_signing_is_refused():
    head, body, sig = _token().split(".")
    claims = json.loads(base64.urlsafe_b64decode(body + "=="))
    claims["roles"] = ["Auditor"]
    forged = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    _refused("bad_token", f"{head}.{forged}.{sig}")


def test_address_may_come_from_preferred_username():
    got = _check(_token(email=None, preferred_username=EMAIL.upper()))
    assert got["email"] == EMAIL


def test_wrong_audience():
    _refused("bad_token", _token(aud="someone-elses-app"))


def test_expired():
    _refused("bad_token", _token(iat=int(time.time()) - 7200, exp=int(time.time()) - 3600))


def test_untrusted_tenant_with_allowed_email():
    """The multi-tenant trap: another company's admin can mint a user with an allowed address."""
    _refused("tenant_not_allowed", _token(tid=OTHER_TID, iss=f"https://login.microsoftonline.com/{OTHER_TID}/v2.0"))


def test_issuer_must_match_the_tokens_own_tenant():
    _refused("bad_issuer", _token(iss=f"https://login.microsoftonline.com/{OTHER_TID}/v2.0"))


def test_nonce_mismatch():
    _refused("bad_nonce", _token(), nonce="other")


def test_email_not_allowed():
    _refused("email_not_allowed", _token(email="stranger@example.com"))


def test_hs256_and_none_are_refused():
    now = int(time.time())
    claims = {"aud": CID, "iss": f"https://login.microsoftonline.com/{TID}/v2.0", "tid": TID, "iat": now,
              "exp": now + 600, "nonce": NONCE, "email": EMAIL}
    _refused("bad_alg", jwt.encode(claims, "secret" * 8, algorithm="HS256", headers={"kid": "k1"}))
    _refused("bad_alg", jwt.encode(claims, None, algorithm="none", headers={"kid": "k1"}))


def test_token_signed_by_another_key():
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    raw = jwt.encode({"aud": CID, "iss": f"https://login.microsoftonline.com/{TID}/v2.0", "tid": TID, "iat": now,
                      "exp": now + 600, "nonce": NONCE, "email": EMAIL}, other, algorithm="RS256", headers={"kid": "k1"})
    _refused("bad_token", raw)


def test_unknown_key_id_is_reported_so_keys_can_be_refetched():
    _refused("unknown_key", _token(), jwks={"keys": []})


def test_garbage():
    _refused("malformed", "not.a.jwt")


# ----- the routes and the session -----

def _configure(on=True):
    msauth.CLIENT_ID, msauth.CLIENT_SECRET = (CID, "s3cret") if on else ("", "")
    msauth.TENANTS, msauth.EMAILS = ({TID}, {EMAIL}) if on else (set(), set())
    main.APP_DRIVE_SA = "runtime@project.iam.gserviceaccount.com" if on else ""
    main.PUBLIC_URL = "https://app.example"
    main.FERNET = Fernet(os.environ["SESSION_KEY"].encode())


def _client():
    from fastapi.testclient import TestClient
    return TestClient(main.app, follow_redirects=False, base_url="https://app.example")


def test_off_by_default_and_login_unchanged():
    _configure(False)
    c = _client()
    assert c.get("/auth/microsoft/login").status_code == 503
    assert "Microsoft" not in c.get("/auth/login").text  # no chooser when Microsoft is not configured


def test_login_redirects_with_pkce_state_and_nonce():
    _configure(True)
    r = _client().get("/auth/microsoft/login?next=/x")
    assert r.status_code == 307
    loc = r.headers["location"]
    assert loc.startswith("https://login.microsoftonline.com/organizations/oauth2/v2.0/authorize?")
    for part in ("client_id=" + CID, "code_challenge_method=S256", "state=", "nonce=", "code_challenge="):
        assert part in loc
    assert "mna_ms=" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]


def test_chooser_when_configured():
    _configure(True)
    t = _client().get("/auth/login?next=/screen").text
    assert "provider=google" in t and "/auth/microsoft/login" in t
    assert "align-items: center; justify-content: center" in t  # centered on the page
    assert "Sign in with Google" in t and "Sign in with Microsoft" in t


def test_callback_rejects_wrong_state():
    _configure(True)
    c = _client()
    c.get("/auth/microsoft/login")
    assert c.get("/auth/microsoft/callback?code=abc&state=forged").status_code == 400


def _ms_cookie(**over):
    s = {"email": EMAIL, "prov": "ms", "tid": TID}
    s.update(over)
    return main.FERNET.encrypt(json.dumps(s).encode()).decode()


def test_ms_session_reads_through_the_app_identity():
    import asyncio

    from starlette.requests import Request
    _configure(True)
    main.appdrive.token = lambda sa: "app-token-for-" + sa
    scope = {"type": "http", "headers": [(b"cookie", f"{main.COOKIE}={_ms_cookie()}".encode())]}
    s, at = asyncio.run(main._access_token(Request(scope), {}))
    assert at == "app-token-for-runtime@project.iam.gserviceaccount.com" and main._who(s) == "ms:" + EMAIL


def test_ms_session_ends_when_removed_from_the_list():
    import asyncio

    from fastapi import HTTPException
    from starlette.requests import Request
    _configure(True)
    scope = {"type": "http", "headers": [(b"cookie", f"{main.COOKIE}={_ms_cookie(email='gone@example.com')}".encode())]}
    try:
        asyncio.run(main._access_token(Request(scope), {}))
    except HTTPException as e:
        assert e.status_code == 401
        return
    raise AssertionError("expected 401")


def test_ms_session_cannot_upload():
    _configure(True)
    c = _client()
    c.cookies.set(main.COOKIE, _ms_cookie())
    r = c.post("/api/drive/upload", files={"file": ("a.txt", b"x")})
    assert r.status_code == 403 and "Google sign-in" in r.text


def _ms_client(entries):
    """Client signed in with Microsoft; the catalog is faked and any real Drive call fails the test."""
    _configure(True)
    main.appdrive.token = lambda sa: "app-token"

    async def fake_catalog(at, who, fresh=False):
        return entries

    async def no_drive(*a, **k):
        raise AssertionError("Drive was called")

    main._catalog, main._drive = fake_catalog, no_drive
    c = _client()
    c.cookies.set(main.COOKIE, _ms_cookie())
    return c


def test_ms_session_cannot_browse_folders():
    c = _ms_client([])
    for url in ("/api/drive/files", "/api/drive/files?folder=abc", "/api/drive/files?q=notes"):
        r = c.get(url)
        assert r.status_code == 403 and "connected to the app" in r.text, url


def test_ms_session_cannot_open_files_the_app_does_not_use():
    c = _ms_client([{"id": "linked1"}])
    for url in ("/api/drive/files/secret9", "/api/drive/files/secret9/content", "/api/drive/files/secret9/table"):
        r = c.get(url)
        assert r.status_code == 403 and "connected to the app" in r.text, url


def test_ms_session_may_open_a_file_the_app_ties_to_a_screen():
    import asyncio
    _ms_client([{"id": "linked1"}])
    asyncio.run(main._ms_connected_only({"prov": "ms", "email": EMAIL}, "t", "linked1"))  # no error


def test_google_session_is_not_limited_by_the_ms_rule():
    import asyncio
    _ms_client([])
    asyncio.run(main._ms_connected_only({"email": "a@b.com"}, "t", "anything"))  # no error


SHEET = "application/vnd.google-apps.spreadsheet"
ENTRY = {"id": "linked1", "name": "MNA_Data_ProjectThermostatPriceScenarios_draft_v08_XC", "mimeType": SHEET,
         "modifiedTime": "2026-12-01T00:00:00Z", "webViewLink": "https://docs.google.com/spreadsheets/d/linked1/edit",
         "editor": "x", "folder": "/02", "project": "thermostat", "screens": ["Main"], "series": "s", "version": 8,
         "workbook": True}


def _fake_drive_for_download():
    import httpx
    calls = []

    async def fake(at, method, url, **k):
        calls.append((url, k.get("params")))
        if url.endswith("/export"):
            return httpx.Response(200, content=b"XLSXBYTES", headers={"content-type": "application/octet-stream"})
        if (k.get("params") or {}).get("fields") == "parents":  # the project-folder check walks up to ROOT
            return httpx.Response(200, json={"parents": ["root-for-tests"]})
        return httpx.Response(200, json={"name": ENTRY["name"], "mimeType": SHEET})

    main._drive = fake
    main.ROOT = "root-for-tests"  # empty in the test environment, and the folder check needs a real id
    return calls


def test_ms_source_links_go_through_the_app_not_google():
    c = _ms_client([dict(ENTRY)])
    r = c.get("/api/sources?screen=Main&project=thermostat")
    assert r.status_code == 200
    files = r.json()["files"]
    assert files and files[0]["webViewLink"] == "/api/drive/files/linked1/content", files


def test_google_source_links_still_open_in_google():
    import asyncio
    assert main._file_link({"email": "a@b.com"}, "x", "https://docs.google.com/x") == "https://docs.google.com/x"
    assert main._file_link({"prov": "ms"}, "x", "https://docs.google.com/x") == "/api/drive/files/x/content"


def test_ms_session_can_download_a_linked_sheet_as_excel():
    c = _ms_client([dict(ENTRY)])
    calls = _fake_drive_for_download()
    r = c.get("/api/drive/files/linked1/content")
    assert r.status_code == 200 and r.content == b"XLSXBYTES"
    assert ".xlsx" in r.headers["content-disposition"]
    assert any(u.endswith("/export") and p["mimeType"].endswith("spreadsheetml.sheet") for u, p in calls)


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)


# ----- guests through one home tenant (MS_HOME_TENANT) -----

def _home(tid):
    """Set the home tenant for one test; returns a restore function."""
    old = (msauth.HOME_TENANT, msauth.AUTHORITY)
    msauth.HOME_TENANT = tid
    msauth.AUTHORITY = f"https://login.microsoftonline.com/{tid or 'organizations'}"
    return lambda: (setattr(msauth, "HOME_TENANT", old[0]), setattr(msauth, "AUTHORITY", old[1]))


def test_a_guest_signs_in_through_the_home_tenant_with_its_roles():
    restore = _home(TID)
    try:
        guest = _token(email=None, preferred_username="Partner@Client.example", roles=["Client"])
        out = _check(guest, emails={"partner@client.example"})
        assert out["email"] == "partner@client.example" and out["tid"] == TID and out["roles"] == ["Client"]
    finally:
        restore()


def test_with_a_home_tenant_other_tenants_are_refused_even_if_listed():
    restore = _home(TID)
    try:
        other = _token(tid=OTHER_TID, iss=f"https://login.microsoftonline.com/{OTHER_TID}/v2.0")
        _refused("tenant_not_allowed", other, tenants={TID, OTHER_TID})
    finally:
        restore()


def test_login_goes_to_the_home_tenant():
    _configure(True)
    restore = _home(TID)
    try:
        loc = _client().get("/auth/microsoft/login").headers["location"]
        assert loc.startswith(f"https://login.microsoftonline.com/{TID}/oauth2/v2.0/authorize?")
    finally:
        restore()
