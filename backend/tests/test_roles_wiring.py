"""Roles switched on (G1b step 3). Run: pytest backend/tests

Each request is checked against the signed-in person's role: pages, files and API routes. Drive, Cloud Identity
and sign-in are stand-ins; nothing leaves the machine. Shares the stand-ins of test_audit.
"""
import asyncio, json, os, pathlib, sys, tempfile, time

sys.path.insert(0, os.path.dirname(__file__))
import test_audit as T  # noqa: E402  (sets the app's settings and stand-ins)
from test_audit import main, patched, capture, client  # noqa: E402

from app import access  # noqa: E402

NO_DEAL = "N1"
T.FILES[NO_DEAL] = {"id": NO_DEAL, "name": "MNA_Memo_ClientQuestionDataResidency_draft_v01_MK",
                    "mimeType": "application/pdf", "webViewLink": "https://drive.google.com/file/d/N1",
                    "modifiedTime": "2026-12-01T00:00:00Z"}
SITE = pathlib.Path(tempfile.mkdtemp())
for page in ("Main.html", "Questions.html", "Settings.html", "Comparables.html", "index.html"):
    (SITE / page).write_text(f"<!doctype html><title>{page}</title>")
(SITE / "intermission").mkdir()
(SITE / "intermission" / "Main.html").write_text("<!doctype html><title>Intermission</title>")

SUPER = access.Grants(roles=frozenset({"superuser"}))
USER = access.Grants(roles=frozenset({"user"}))
OWNER = access.Grants(admin=True)  # an administrator
NOBODY = access.Grants()


def session(**extra):
    data = {"email": T.MEMBER, "at": T.ACCESS, "rt": T.REFRESH, "exp": time.time() + 3600, **extra}
    return main.FERNET.encrypt(json.dumps(data).encode()).decode()


def get(path, grants=None, sess=None, auditor=False, method="GET", body=None):
    """GET as a signed-in person with these roles (None: use the real role lookup). Returns (response, audit line)."""
    os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
    swaps = [(main, "SITE", SITE)]
    if grants is not None:
        async def fake_grants(s):
            return grants
        swaps.append((main, "_grants", fake_grants))

    async def fake_auditor(s):
        return auditor
    swaps.append((main, "_auditor", fake_auditor))
    try:
        with patched(*swaps), capture() as lines:
            r = client().request(method, path, headers={"Cookie": f"{main.COOKIE}={sess or session()}"}, **({"json": body} if body is not None else {}))
    finally:
        os.environ.pop("ACCESS_GROUP_DOMAIN", None)
        main._ROLES.clear()
    if r.status_code == 200 and not path.startswith("/api/"):
        assert lines == [], lines  # a page served normally writes no line (G1a), refusals always do
        return r, None
    assert len(lines) == 1, lines
    return r, json.loads(lines[0])


def test_no_role_sees_nothing():
    r, ev = get("/Main.html", NOBODY)
    assert r.status_code == 403 and "don't have a role" in r.text
    assert ev["result"] == "denied"
    r, ev = get("/api/projects", NOBODY)
    assert r.status_code == 403 and r.json()["error"] == main.ROLE_NONE and ev["result"] == "denied"


def test_super_user_and_user_see_deal_screens_on_every_project():
    for g in (SUPER, USER):
        for path in ("/Main.html", "/Comparables.html", "/intermission/Main.html", "/", "/index.html"):
            r, ev = get(path, g)
            assert r.status_code == 200, path


def test_super_user_and_user_are_refused_the_internal_screens_and_it_is_logged():
    for g in (SUPER, USER):
        for path in ("/Questions.html", "/Settings.html"):
            r, ev = get(path, g)
            assert r.status_code == 403 and "include this screen" in r.text, path
            assert ev["result"] == "denied" and ev["user"] == T.MEMBER


def test_administrators_see_the_internal_screens():
    assert get("/Questions.html", OWNER)[0].status_code == 200


def test_an_auditor_can_open_settings_for_the_audit_log():
    assert get("/Settings.html", USER, auditor=True)[0].status_code == 200


def test_files_tied_to_no_project_are_for_administrators_only():
    r, ev = get("/api/drive/files/F1", USER)  # a Project Thermostat file
    assert r.status_code == 200 and ev["deal"] == "thermostat"
    r, ev = get(f"/api/drive/files/{NO_DEAL}/content", SUPER)
    assert r.status_code == 403 and ev["result"] == "denied" and ev["file_id"] == NO_DEAL
    assert T.FILE_BODY not in r.content
    assert get(f"/api/drive/files/{NO_DEAL}/content", OWNER)[0].status_code == 200


def test_folder_browsing_and_unlisted_routes_are_refused_to_non_administrators():
    assert get("/api/drive/files", SUPER)[0].status_code == 403  # browsing the tree: the administrators' tool
    assert get("/api/drive/files", OWNER)[0].status_code == 200
    r, ev = get("/api/sources?screen=Questions", SUPER)  # a source list for a team-only screen
    assert r.status_code == 403 and ev["result"] == "denied"


def test_microsoft_roles_come_from_the_signed_token():
    ms = session(prov="ms", tid="t1", roles=["SuperUser"], email="client@contoso.com")
    with patched((main.msauth, "allowed", lambda e, t: True)):
        assert get("/Main.html", sess=ms)[0].status_code == 200
        r, ev = get("/Questions.html", sess=ms)
    assert r.status_code == 403 and ev["result"] == "denied"


def test_google_roles_from_the_groups_are_kept_five_minutes():
    asked = []

    async def in_group(at, group, email, what="group", missing_ok=False):
        asked.append(group)
        return group == "mna-superuser@example.com"

    with patched((main.appdrive, "token", lambda sa, scopes=None: "READER-TOKEN"), (main, "_in_group", in_group)):
        os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
        try:
            g1 = asyncio.run(main._grants({"email": "c@x.com"}))
            g2 = asyncio.run(main._grants({"email": "c@x.com"}))
        finally:
            os.environ.pop("ACCESS_GROUP_DOMAIN", None)
            main._ROLES.clear()
    assert g1 == g2 == SUPER
    assert len(asked) == 6  # the groups asked until each role is found ("client" is skipped: already a super user); asked once, the second request used the kept answer


def test_a_lookup_outage_refuses_instead_of_guessing():
    async def broken(at, group, email, what="group", missing_ok=False):
        raise main.HTTPException(503, "The app could not check the role group (500). Tell the team.")

    with patched((main.appdrive, "token", lambda sa, scopes=None: "READER-TOKEN"), (main, "_in_group", broken)):
        r, ev = get("/Main.html")
    assert r.status_code == 503 and ev["result"] == "error"


def test_roles_off_when_no_domain_is_set():
    os.environ.pop("ACCESS_GROUP_DOMAIN", None)
    with patched((main, "SITE", SITE)), capture():
        r = client().get("/Questions.html", headers={"Cookie": f"{main.COOKIE}={session()}"})
    assert r.status_code == 200


def test_compliance_preview_computes_and_writes_nothing():
    """Settings > Project settings: the team tries a deal's settings; the app only works out the result."""
    from app import compliance
    before = compliance.DECLARATIONS.read_text(encoding="utf-8")
    d = json.dumps({"storage": {"service": "microsoft-365", "country": "CA-QC"}, "users": {"countries": ["CA-QC"]}})
    import urllib.parse
    r, line = get("/api/compliance/preview?project=thermostat&d=" + urllib.parse.quote(d), OWNER)
    assert r.status_code == 200 and line["action"] == "ai.compliance"
    body = r.json()
    assert body["changed"] is True and body["status"]["deal"] == "thermostat"
    assert json.loads(body["file_text"])["deals"]["thermostat"]["storage"]["service"] == "microsoft-365"
    assert compliance.DECLARATIONS.read_text(encoding="utf-8") == before  # nothing written
    assert get("/api/compliance/preview?project=thermostat&d=%7B%7D", SUPER)[0].status_code == 403
    assert get("/api/compliance/preview?project=nobody", OWNER)[0].status_code == 404
    assert get("/api/compliance/preview?project=thermostat&d=%7Bbad", OWNER)[0].status_code == 400


def test_a_view_only_user_cannot_download_their_own_case_and_it_is_logged():
    r, ev = get("/api/export/model?project=thermostat", USER, method="POST", body={"note": "x"})
    assert r.status_code == 403 and r.json()["error"] == main.ROLE_VIEW_ONLY
    assert ev["result"] == "denied" and ev["action"] == "export.model"


def test_super_users_and_administrators_get_past_the_view_only_check():
    for g in (SUPER, OWNER):
        r, ev = get("/api/export/model?project=thermostat", g, method="POST", body={"note": "x"})
        assert r.status_code != 403, g  # the request body is not a real case, so it may fail later, but not on the role


def test_me_tells_the_screens_whether_this_person_may_model():
    for g, role, can in ((OWNER, "administrator", True), (SUPER, "superuser", True), (USER, "user", False)):
        r, ev = get("/api/me", g)
        assert r.status_code == 200, role
        assert r.json()["role"] == role and r.json()["canModel"] is can


def test_new_role_groups_not_created_yet_do_not_lock_everyone_out():
    """9 Dec 2026: the app asked for mna-administrator@ etc. before they existed and refused every sign-in with a 503.
    A group that is not there has no members; the old groups still give access."""
    async def in_group(at, group, email, what="group", missing_ok=False):
        if group in ("mna-administrator@example.com", "mna-superuser@example.com", "mna-user@example.com"):
            return None  # not created yet
        return group == "mna-coowner@example.com"

    with patched((main.appdrive, "token", lambda sa, scopes=None: "READER-TOKEN"), (main, "_in_group", in_group)):
        os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
        try:
            g = asyncio.run(main._grants({"email": "o@x.com"}))
        finally:
            os.environ.pop("ACCESS_GROUP_DOMAIN", None)
            main._ROLES.clear()
    assert g.admin


def test_no_role_group_at_all_still_refuses():
    async def none(at, group, email, what="group", missing_ok=False):
        return None

    with patched((main.appdrive, "token", lambda sa, scopes=None: "READER-TOKEN"), (main, "_in_group", none)):
        os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
        try:
            try:
                asyncio.run(main._grants({"email": "o@x.com"}))
            except main.HTTPException as e:
                assert e.status_code == 503 and "any role group" in e.detail
            else:
                raise AssertionError("with no readable role group, access must be refused")
        finally:
            os.environ.pop("ACCESS_GROUP_DOMAIN", None)
            main._ROLES.clear()


def test_in_group_reads_a_missing_group_as_none_only_when_told_to():
    class Resp:
        def __init__(self, code, body=None): self.status_code, self._b = code, body or {}
        def json(self): return self._b

    def client(lookup_code):
        class C:
            def __init__(self, *a, **k): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *a): return False
            async def get(self, url, **k):
                return Resp(lookup_code, {"name": "groups/1"}) if "groups:lookup" in url else Resp(200)
        return C

    for code in (403, 404):
        with patched((main.httpx, "AsyncClient", client(code))):
            main._group_name.clear()
            assert asyncio.run(main._in_group("t", "g@x.com", "a@x.com", "role group", missing_ok=True)) is None
            try:
                asyncio.run(main._in_group("t", "g@x.com", "a@x.com", "role group"))
            except main.HTTPException as e:
                assert e.status_code == 503
            else:
                raise AssertionError("the auditor lookup must still fail when its group is missing")
    with patched((main.httpx, "AsyncClient", client(500))):
        main._group_name.clear()
        try:
            asyncio.run(main._in_group("t", "g@x.com", "a@x.com", "role group", missing_ok=True))
        except main.HTTPException as e:
            assert e.status_code == 503  # a real outage is still not a quiet "no"
        else:
            raise AssertionError("a 500 is an outage, not a missing group")
    main._group_name.clear()
