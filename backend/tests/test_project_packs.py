import re
"""Project packs in the deployed app (E2). Run: python backend/tests/test_project_packs.py   (or: pytest backend/tests)

Builds the live site (as the Dockerfile does) and checks that Project Intermission has its own screens, tagged with
its project, and that every project menu links to the others. Nothing leaves the machine.
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
PACK = ROOT / "projects" / "intermission" / "screens"


def _build():
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_static.py"), "--live"], cwd=ROOT, check=True,
                   capture_output=True)


def test_intermission_is_in_the_live_site():
    _build()
    want = {p.name.replace(".dc.html", ".html") for p in PACK.glob("*.dc.html")}
    have = {p.name for p in (SITE / "intermission").glob("*.html")}
    assert want and want <= have, sorted(want - have)
    for name in want:
        page = (SITE / "intermission" / name).read_text(encoding="utf-8")
        assert '<body data-project="intermission">' in page, name  # sources and number look-ups ask for Intermission
        assert "Sign out" in page, name  # the same signed-in box as every page
        # every workbook link on an Intermission page opens Intermission's own files, never the default deal's
        for href in re.findall(r'href="(/api/workbook/[^"]*)"', page):
            assert href.endswith("?project=intermission"), (name, href)


def test_every_project_menu_links_to_the_others():
    _build()
    for f in SITE.glob("*.html"):
        page = f.read_text(encoding="utf-8")
        if re.search(r'<a href="Main\.html"[^>]*><span[^>]*>Project Thermostat</span>', page):  # pages with the project menu
            assert 'href="intermission/Main.html"' in page, f.name
    for f in (SITE / "intermission").glob("*.html"):
        page = f.read_text(encoding="utf-8")
        if "data-menu" in page:
            for href in ("../Main.html", "../Projects.html", "../Repository.html"):
                assert f'href="{href}"' in page, (f.name, href)
    assert 'href="intermission/Main.html"' in (SITE / "Projects.html").read_text(encoding="utf-8")


if __name__ == "__main__":
    test_intermission_is_in_the_live_site()
    test_every_project_menu_links_to_the_others()
    print("ok")


def test_every_deal_uses_the_default_deals_menu():
    """The default deal's Deal overview is the app's page setup: every deal's screens carry its menu (tools/deal_nav.py)."""
    import json
    import pathlib
    import sys
    root = pathlib.Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools"))
    import deal_nav
    reg = json.loads((root / "backend" / "app" / "projects.json").read_text(encoding="utf-8"))
    for folder in (root / "projects").glob("*/screens"):
        deal = folder.parent.name
        if deal not in reg["projects"]:
            continue
        names = {f.name for f in folder.glob("*.dc.html")}
        titles = {}
        for f in folder.glob("*.dc.html"):
            for href, text in re.findall(r'<a href="([^"]+\.dc\.html)"[^>]*>([^<]+)</a>', deal_nav.nav_of(f.read_text(encoding="utf-8"))):
                titles.setdefault(href, text)
        for f in folder.glob("*.dc.html"):
            assert deal_nav.nav_of(f.read_text(encoding="utf-8")) == deal_nav.render(deal, f.name, names, titles), \
                f"{deal}/{f.name}: menu differs from the default deal's; run the deal's build"


def test_every_deals_guide_lists_every_feature():
    """How it works opens with the same feature list on every deal (tools/app_guide.py)."""
    import pathlib
    import sys
    root = pathlib.Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools"))
    import app_guide
    for folder, top in app_guide.folders():
        page = (folder / "HowItWorks.dc.html").read_text(encoding="utf-8")
        names = {p.name for p in folder.glob("*.dc.html")}
        assert app_guide.START in page, f"{folder}: no feature list; run python tools/app_guide.py"
        assert app_guide.render(page, names, top) == page, f"{folder}: feature list is out of date; run python tools/app_guide.py"


def test_every_feature_has_a_line_in_the_guide():
    """A new screen, live panel or /api/ call the screens make needs a line in tools/app_guide.py FEATURES."""
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
    import app_guide
    assert app_guide.coverage() == []


def test_the_guide_notices_a_missing_feature():
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
    import app_guide
    saved = app_guide.FEATURES
    try:
        app_guide.FEATURES = [(g, [i for i in items if i[0] not in ("Audit log", "Adjustable dashboard")]) for g, items in saved]
        gaps = app_guide.coverage()
    finally:
        app_guide.FEATURES = saved
    assert "audit_live has no line" in gaps and "api/audit has no line" in gaps and "dashboard_live has no line" in gaps
