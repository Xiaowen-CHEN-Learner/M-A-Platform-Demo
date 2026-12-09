"""Run: python backend/tests/test_compliance.py  (or pytest). AI compliance: the rule, the gate and the Settings panel."""
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import compliance as C
from app import inference as I

QC_ALL = {"storage": {"service": "microsoft-365", "country": "CA-QC"}, "users": {"countries": ["CA-QC"]}}
PIA = {"acknowledged_by": "DL", "on": "2026-12-08"}


def st(cfg, place="CA-QC", app="northamerica-northeast1"):
    return C.status("x", place, app, cfg)


def test_everything_in_quebec_is_compliant():
    s = st(QC_ALL)
    assert s["compliant"] and s["needs"] == [] and not s["outside_quebec"]


def test_outside_quebec_needs_the_assessment_when_personal_information_is_held():
    s = st(QC_ALL, place="US")
    assert not s["compliant"] and any("privacy impact assessment" in n for n in s["needs"])
    assert st({**QC_ALL, "pia": PIA}, place="US")["compliant"]
    assert st({**QC_ALL, "pia": PIA}, place="US")["pia"]["acknowledged_by"] == "DL"
    # the app host counts as a place too
    assert not st(QC_ALL, app="us-east4")["compliant"]
    assert st({**QC_ALL, "pia": PIA}, app="us-east4")["compliant"]
    # Canada without a named province can include provinces outside Quebec
    assert not st(QC_ALL, place="CA")["compliant"]
    # an acknowledgement with no name or no date does not count
    assert not st({**QC_ALL, "pia": {"acknowledged_by": "DL"}}, place="US")["compliant"]


def test_no_exemption_for_any_deal_and_personal_information_is_assumed():
    assert st(QC_ALL)["personal_information"] is True
    assert not st({"storage": {"service": "microsoft-365", "country": "US"}, "users": {"countries": ["US"]}})["compliant"]
    # attesting there is no personal information removes only the assessment requirement
    na = {"storage": {"service": "microsoft-365", "country": "US"}, "users": {"countries": ["US"]},
          "no_personal_information": {"attested_by": "DL", "on": "2026-12-08"}}
    assert st(na, place="US", app="us-east4")["compliant"]
    assert not st({**na, "no_personal_information": {"attested_by": "DL"}}, place="US", app="us-east4")["compliant"]
    # the attestation needs no country declarations, but the model and the app region must still be known
    bare = {"no_personal_information": {"attested_by": "DL", "on": "2026-12-08"}}
    assert st(bare, place="US", app="us-east4")["compliant"]
    assert not st(bare, place=None, app="us-east4")["compliant"] and not st(bare, place="US", app="")["compliant"]
    # the shipped declarations: Intermission attests no personal information; Thermostat does not
    assert C.status("intermission", "US", "us-east4")["compliant"]
    assert not C.status("thermostat", "US", "us-east4")["compliant"]


def test_missing_or_unknown_fails_closed():
    assert not C.status("nobody", "CA-QC", "northamerica-northeast1", {})["compliant"]
    s = st({"storage": {"service": "dropbox", "country": "CA-QC"}, "users": {"countries": ["CA-QC"]}})
    assert "Storage service is not declared." in s["needs"]
    assert not st(QC_ALL, place=None)["compliant"]  # no model configured
    assert not st(QC_ALL, app="")["compliant"]
    assert not st({**QC_ALL, "users": {"countries": ["Mars"]}})["compliant"]
    # a country the app has no rule for is never compliant, even with the assessment
    assert not st({**QC_ALL, "users": {"countries": ["OTHER"]}, "pia": PIA})["compliant"]


def test_countries_of_places():
    assert C.country_of_inference("CA-QC") == "CA-QC" and C.country_of_inference("CA-ON") == "CA-OTHER"
    assert C.country_of_inference("CA") == "CA-OTHER" and C.country_of_inference("US") == "US" and C.country_of_inference(None) is None
    assert C.country_of_app("northamerica-northeast1") == "CA-QC" and C.country_of_app("us-east4") == "US"
    assert C.country_of_app("northamerica-northeast2") == "CA-OTHER" and C.country_of_app("") is None


def test_require_message():
    old = C.config
    C.config = lambda d: {}
    try:
        C.require("thermostat", "Ask the evidence", "US", "us-east4"); assert False
    except C.NotCompliant as e:
        assert str(e) == "AI compliance is required for Ask the evidence." and e.reasons
    finally:
        C.config = old


def test_gateway_withholds_noncompliant_deals():
    analysis = {"deals": [{"deal": "thermostat"}, {"deal": "intermission"}], "findings": [
        {"text": "8 of 50 thermostat comparables are platforms.", "support": "8/50", "records": ["thermostat:CO-01"], "label": "requires_verification"},
        {"text": "2 of 9 intermission comparables are platforms.", "support": "2/8", "records": ["intermission:INT-05"], "label": "requires_verification"}]}
    cfgs = {"thermostat": {}, "intermission": {**QC_ALL, "pia": PIA}}
    old = C.config
    C.config = lambda d: cfgs.get(d, {})
    os.environ["APP_REGION"] = "us-east4"
    cfg = {"provider": "anthropic", "region": "", "model": "claude-x", "project": "", "residency": ""}

    async def fake(c, prompt):
        assert "thermostat comparables" not in prompt  # the non-compliant deal never reaches the model
        return json.dumps({"sentences": [{"text": "2 of 9 Intermission peers are platforms.", "cites": ["F02"]}]})
    try:
        out = asyncio.run(I.summarise(analysis, cfg, call=fake))
        assert len(out["sentences"]) == 1 and out["withheld"][0]["reason"] == "thermostat: AI compliance is required for the repository summary."
        # nothing compliant: refused outright with the message
        cfgs["intermission"] = {}
        try:
            asyncio.run(I.summarise(analysis, cfg, call=fake)); assert False
        except I.Refused as e:
            assert str(e) == "AI compliance is required for the repository summary."
        # a deal narrowed by INFERENCE_RESIDENCY stays narrowed
        cfgs["intermission"] = {**QC_ALL, "pia": PIA}
        out = asyncio.run(I.summarise(analysis, {**cfg, "residency": "intermission=CA-QC"}, call=fake))
        assert out["sentences"] == [] and "may not be processed in US" in out["withheld"][1]["reason"]
    finally:
        C.config = old
        os.environ.pop("APP_REGION", None)


def test_declarations_file_is_well_formed():
    d = json.load(open(C.DECLARATIONS, encoding="utf-8"))["deals"]
    assert set(d) == set(C.deals())  # every deal has an entry, none is exempt
    for deal, c in d.items():
        assert c.get("storage", {}).get("service") in C.STORAGE_SERVICES or not c.get("storage")
        for code in [c.get("storage", {}).get("country"), *c.get("users", {}).get("countries", [])]:
            assert code is None or code in C.COUNTRIES, (deal, code)


def test_terms_links_are_https_and_cover_each_service():
    for group, links in C.TERMS.items():
        assert links and all(u.startswith("https://") for _, u in links), group
    assert set(C.SERVICE_TERMS.values()) <= set(C.TERMS)
    # Settings shows the same links the code holds
    page = open(os.path.join(os.path.dirname(__file__), "..", "..", "screens", "Settings.dc.html"), encoding="utf-8").read()
    for links in C.TERMS.values():
        for _, u in links:
            assert u in page, u


def test_routes_have_an_audit_action_and_a_role_rule():
    from app import audit, main
    for path in ("/api/compliance/status", "/api/compliance/preview"):
        assert audit.action_for("GET", path)[0] == "ai.compliance", path
        assert any(rx.fullmatch(path) and screen == "Settings" for rx, screen in main.API_SCREEN), path


def test_countries_outside_the_rule_need_counsel():
    assert set(C.RULED) <= set(C.COUNTRIES) and "OTHER" in C.COUNTRIES
    for code in set(C.COUNTRIES) - set(C.RULED):  # any country the rule does not cover blocks a deal with personal information
        s = st({**QC_ALL, "users": {"countries": ["CA-QC", code]}, "pia": PIA})
        assert not s["compliant"] and any("no rule" in n for n in s["needs"]), code
    na = {"no_personal_information": {"attested_by": "DL", "on": "2026-12-08"}, "users": {"countries": ["GB"]}}
    assert st(na)["compliant"]  # without personal information the cross-border rule does not apply


def test_clean_keeps_only_known_settings():
    junk = {"storage": {"service": "dropbox", "country": "CA-QC", "x": 1}, "users": {"countries": ["US", "US", "Mars"]},
            "pia": {"acknowledged_by": " DL ", "on": "8 Dec"}, "no_personal_information": {"attested_by": "", "on": ""},
            "data_tier": {"tier": "T9"}, "price": 123, "users_extra": "x"}
    assert C.clean(junk) == {"storage": {"country": "CA-QC"}, "users": {"countries": ["US"]},
                             "pia": {"acknowledged_by": "DL", "on": ""}}
    assert C.clean("not a dict") == {} and C.clean({"storage": "x", "users": ["US"]}) == {}
    # a half-filled acknowledgement is kept as typed but never counts
    assert not st({**QC_ALL, "pia": {"acknowledged_by": "DL", "on": ""}}, place="US")["compliant"]


def test_proposed_file_changes_only_that_deal():
    now = open(C.DECLARATIONS, encoding="utf-8").read()
    assert C.dump(json.loads(now)) == now  # the file is kept in the layout the proposal writes
    for d in C.deals():  # proposing a deal's own settings changes nothing
        assert C.proposed_file(d, C.config(d)) == now
    new = json.loads(C.proposed_file("thermostat", {**C.config("thermostat"), "storage": {"service": "microsoft-365", "country": "CA-QC"}}))
    old = json.loads(now)
    assert new["deals"]["thermostat"]["storage"] == {"service": "microsoft-365", "country": "CA-QC"}
    assert new["deals"]["intermission"] == old["deals"]["intermission"] and new["_about"] == old["_about"]
    assert C.edit_url().startswith("https://github.com/") and C.edit_url().endswith("/edit/main/" + C.FILE)


def test_static_settings_shows_each_deals_declarations():
    """The canvas Settings screen lists every deal's settings as compliance.json has them (the deployed app shows the
    same settings as dropdowns), and keeps project settings apart from the workspace ones."""
    import html, re
    page = open(os.path.join(os.path.dirname(__file__), "..", "..", "screens", "Settings.dc.html"), encoding="utf-8").read()
    sec = re.search(r'<section id="project-settings".*?</section>', page, re.S).group(0)
    for d, name in C.names().items():
        assert name in sec, name
    for label, _ in C.describe({}):
        row = re.search(r">" + re.escape(html.escape(label, quote=False)) + r"</th>(.*?)</tr>", sec, re.S)
        assert row, label
        want = [html.escape(dict(C.describe(C.config(d)))[label], quote=False) for d in C.deals()]
        assert re.findall(r"<td[^>]*>(.*?)</td>", row.group(1)) == want, (label, want)
    rest = page.replace(sec, "")
    assert "Project Thermostat" not in rest and "Project Intermission" not in rest  # workspace settings name no project
    assert "every deal" not in page  # one place for AI compliance per project, not a second list
    assert "/api/compliance/preview" in open(os.path.join(os.path.dirname(__file__), "..", "live", "compliance_live.html"), encoding="utf-8").read()


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
