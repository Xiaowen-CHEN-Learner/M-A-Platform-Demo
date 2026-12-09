"""Three scenarios (05) and the Adjustable dashboard (06), split on 8 Dec 2026. Run: pytest backend/tests

Every deal has both screens. The fixed cases and their workbook downloads are on Three scenarios; the dashboard keeps
the slot for the live inputs and the questions and answers. Nothing leaves the machine.
"""
import json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import access, catalog as C

REG = json.loads((ROOT / "backend" / "app" / "projects.json").read_text(encoding="utf-8"))


def _folders():
    """Each deal's screens folder: the default deal's screens/ and every project pack."""
    out = {REG["default"]: ROOT / "screens"}
    out.update({p.parent.name: p for p in (ROOT / "projects").glob("*/screens")})
    return out


def _main(page: str) -> str:
    return page[page.index("<main"): page.index("</main>")]


def test_every_deal_has_both_screens_in_menu_order():
    for deal, folder in _folders().items():
        for name in ("Scenarios", "Dashboard"):
            assert (folder / f"{name}.dc.html").exists(), (deal, name)
        nav = (folder / "Main.dc.html").read_text(encoding="utf-8")
        nav = nav[nav.index("<nav"): nav.index("</nav>")]
        got = re.findall(r'<a href="(Scenarios|Dashboard)\.dc\.html"[^>]*><span[^>]*>(\d\d)</span>([^<]+)</a>', nav)
        assert got == [("Scenarios", "05", "Three scenarios"), ("Dashboard", "06", "Adjustable dashboard")], (deal, got)
        order = json.loads((folder / "canvas.json").read_text(encoding="utf-8"))["order"]
        assert order.index("Scenarios.dc.html") + 1 == order.index("Dashboard.dc.html"), deal


def test_fixed_cases_are_on_three_scenarios_and_inputs_on_the_dashboard():
    for deal, folder in _folders().items():
        cases = _main((folder / "Scenarios.dc.html").read_text(encoding="utf-8"))
        dash = _main((folder / "Dashboard.dc.html").read_text(encoding="utf-8"))
        # the three prices the live app reads, and the comparison that follows the client's price
        assert sorted(re.findall(r'data-cpk="(base|bull|bear)"', cases)) == ["base", "bear", "bull"], deal
        assert 'data-cp="price"' in cases and len(re.findall(r'data-cp="sgap"', cases)) == 3, deal
        assert 'id="saved-h"' in cases and 'id="dl-h"' in cases, deal
        assert 'href="Dashboard.dc.html"' in cases, deal  # the way to the reader's own inputs
        # the dashboard keeps the live slot and the answers; the fixed cases are no longer repeated on it
        assert '<div id="live-slot"></div>' in dash and 'id="qa-h"' in dash, deal
        assert 'id="saved-h"' not in dash and "data-cpk" not in dash, deal
        assert dash.count('data-cp="price"') == 1, deal  # keeps the "price set for this tab" bar, and its way back, on the dashboard
        assert 'href="Scenarios.dc.html"' in dash, deal
        assert "live-slot" not in cases, deal  # no live panel on the fixed cases


def test_downloads_open_each_deals_own_workbooks():
    """In the deployed build every download button on Three scenarios is a link to that deal's workbook."""
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_static.py"), "--live"], cwd=ROOT, check=True, capture_output=True)
    for deal in _folders():
        site = ROOT / "site" / ("" if deal == REG["default"] else deal)
        page = (site / "Scenarios.html").read_text(encoding="utf-8")
        links = dict(re.findall(r'<a href="(/api/workbook/[^"]+)"[^>]*>([^<]+)</a>', _main(page)))
        assert f"/api/workbook/model?project={deal}" in links and f"/api/workbook/model/open?project={deal}" in links, (deal, links)
        books = REG["projects"][deal]["workbooks"]
        for href in links:  # only workbooks the deal has, and none left as a dead button
            assert re.match(r"/api/workbook/([a-z0-9-]+)", href).group(1) in books, (deal, href)
        # each fixed case as an Excel model the app builds: three statements, DCF and LBO
        models = dict(re.findall(r'<a href="(/api/export/scenario[^"]+)"[^>]*>([^<]+)</a>', _main(page)))
        assert models == {f"/api/export/scenario?project={deal}&amp;case={c}": f"Download the {c} case model" for c in ("base", "bull", "bear")}, (deal, models)
        assert "<button" not in _main(page), deal
        assert 'id="live-dash"' not in page, deal  # the inputs stay on the dashboard
        assert 'id="live-dash"' in (site / "Dashboard.html").read_text(encoding="utf-8"), deal


def test_roles_and_sources_cover_the_new_screen():
    assert access.SCREENS["Scenarios"] == access.SCREENS["Dashboard"]  # a deal screen: every role, like the dashboard
    f = lambda name, desc="", mod="2026-11-20T00:00:00Z": {"id": name, "name": name, "mimeType": C.SHEET, "modifiedTime": mod,
                                                           "description": desc, "webViewLink": "https://x/" + name}
    # a deal's price workbook is tied to the screen by its name, with no code and no Drive description
    s = C.screens_of("MNA_Data_ProjectIntermission_PriceScenarios_v02", "intermission")
    assert "Scenarios" in s and s[:4] == ["Model", "Dashboard", "Main", "HowItWorks"]  # the older screens keep their order
    assert "Scenarios" not in C.screens_of("MNA_Data_ProjectIntermissionFinancials_draft_v01_JM", "intermission")
    # Project Thermostat's two workbooks name their screens in the Drive description: Scenarios is listed there
    d10 = "project: thermostat; screens: Model, Dashboard, Main, HowItWorks, Scenarios, Financials, Questions\nPrice and scenarios workpaper v10"
    d03 = "project: thermostat; screens: Documents, Financials, Model, Dashboard, Main, HowItWorks, Scenarios, Questions\nDCF and LBO model"
    entries = [C.classify(x) for x in [
        f("MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", d10, "2026-12-05"),
        f("MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC", d03, "2026-12-05"),
        f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK", mod="2026-11-10"),
        f("MNA_Data_ProjectThermostatFinancialsFY2026_draft_v01_MK", mod="2026-11-30"),
        f("MNA_Data_ProjectThermostatForecast_draft_v02_XC", mod="2026-11-12"),
    ]]
    books = [e["name"] for e in C.workbooks_for(entries, "Scenarios", "thermostat")]
    assert books[0] == "MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", books
    assert "MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC" in books and not any("Financials" in b for b in books), books
    # the same two descriptions leave the search order of the older screens as it was
    assert [e["name"] for e in C.workbooks_for(entries, "Questions", "thermostat")] == [
        "MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", "MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC"]
    for screen in ("Model", "Dashboard", "Main"):
        old = [C.classify(dict(x, description=x["description"].replace(" Scenarios,", ""))) for x in [
            f("MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", d10, "2026-12-05"),
            f("MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC", d03, "2026-12-05"),
            f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK", mod="2026-11-10"),
            f("MNA_Data_ProjectThermostatFinancialsFY2026_draft_v01_MK", mod="2026-11-30"),
            f("MNA_Data_ProjectThermostatForecast_draft_v02_XC", mod="2026-11-12"),
        ]]
        assert [e["name"] for e in C.workbooks_for(entries, screen, "thermostat")] == [e["name"] for e in C.workbooks_for(old, screen, "thermostat")], screen


def test_fixed_case_route_builds_every_deals_models():
    """GET /api/export/scenario: each deal's base, bull and bear as an Excel model. The audit line names the deal, nothing else."""
    import io
    from openpyxl import load_workbook
    sys.path.insert(0, os.path.dirname(__file__))
    import test_audit as T
    import test_roles_wiring as W
    for deal in _folders():
        for case in ("base", "bull", "bear"):
            r, ev = T.call("GET", f"/api/export/scenario?project={deal}&case={case}")
            assert r.status_code == 200, (deal, case, r.text[:200])
            T.check_line(ev, "export.model", "ok")
            assert ev["deal"] == deal and case not in json.dumps(ev)
            assert f"{case}_case_model" in r.headers["content-disposition"]
            wb = load_workbook(io.BytesIO(r.content))
            assert {"Inputs", "Three statements", "Price", "DCF", "LBO", "Checks", "Sources"} <= set(wb.sheetnames), (deal, wb.sheetnames)
    assert T.call("GET", "/api/export/scenario?case=nope")[0].status_code == 404
    assert T.call("GET", "/api/export/scenario?case=base", signed_in=False)[0].status_code == 401
    # a deal screen's download: any role may take it, someone with no role may not, and the refusal is logged
    assert W.get("/api/export/scenario?case=bull", W.SUPER)[0].status_code == 200
    r, ev = W.get("/api/export/scenario?case=bull", W.NOBODY)
    assert r.status_code == 403 and ev["result"] == "denied"


def test_the_readers_own_case_is_the_same_model():
    """POST /api/export/model: the dashboard's inputs give the same sheets as a fixed case, for every deal."""
    import io
    from openpyxl import load_workbook
    sys.path.insert(0, os.path.dirname(__file__))
    import test_audit as T
    for deal in _folders():
        r, ev = T.call("POST", f"/api/export/model?project={deal}", json={"case": "bull", "years": [{"g": 4, "m": 11}] * 5, "levers": {"client": 1234567}})
        assert r.status_code == 200 and ev["deal"] == deal and "1234567" not in json.dumps(ev)  # what the reader typed is not logged
        assert "your_case_model" in r.headers["content-disposition"]
        wb = load_workbook(io.BytesIO(r.content))
        assert {"Inputs", "Three statements", "Price", "DCF", "LBO", "Checks", "Sources"} <= set(wb.sheetnames), (deal, wb.sheetnames)


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
