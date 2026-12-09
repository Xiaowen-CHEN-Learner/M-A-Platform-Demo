#!/usr/bin/env python3
"""Build a plain-HTML click-through preview of the prototype into site/.

    python tools/build_static.py          # offline preview
    python tools/build_static.py --live   # deployed app: adds the live panels to Deal overview, Dashboard, Financials and Repository, and makes each workbook button (LIVE_LINKS) open or download that deal's own workpaper
    python tools/build_static.py --project intermission   # one project pack from projects/<name>/screens into site-<name>/ (no live panels)

The main build also puts each project pack (projects/<name>/screens) into site/<name>/, so the deployed app has
every project in backend/app/projects.json: the default deal at /, each other at /<key>/. Every project menu
links to the others.

Reads screens/*.dc.html (the master copy) and writes site/<Name>.html plus
site/index.html (opens Deal overview). No dependencies beyond Python 3.9+.
Open site/index.html in any browser; links and the project dropdown work offline.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "screens"
OUT = ROOT / "site"
PROJECT = sys.argv[sys.argv.index("--project") + 1] if "--project" in sys.argv else None
if PROJECT:  # a project pack is its own click-through site and never gets the team's live Drive panels
    if "--live" in sys.argv:
        sys.exit("--project builds a standalone preview; it cannot be combined with --live")
    SRC = ROOT / "projects" / PROJECT / "screens"
    OUT = ROOT / f"site-{PROJECT}"
    if not SRC.is_dir():
        sys.exit(f"no project pack at {SRC.relative_to(ROOT)}")

MENU_JS = """<script>
document.addEventListener('click', function (e) {
  var b = e.target.closest('[data-menu-toggle]');
  if (b) { var m = b.nextElementSibling; var open = m.hidden; m.hidden = !open; b.setAttribute('aria-expanded', open ? 'true' : 'false'); return; }
  if (e.target.closest('[data-menu] a')) { document.querySelectorAll('[data-menu]').forEach(function (m) { m.hidden = true; }); }
});
</script>"""


def convert(src: str) -> str:
    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1)
    body = src[src.index("<x-dc>") + len("<x-dc>"): src.rindex("</x-dc>")]
    helmet = ""
    m = re.search(r"<helmet>(.*?)</helmet>", body, re.S)
    if m:
        helmet = m.group(1)
        body = body[: m.start()] + body[m.end():]
    # project dropdown: editor bindings -> plain HTML + tiny script
    body = body.replace('onClick="{{toggleMenu}}" aria-expanded="{{menuExpanded}}"', 'data-menu-toggle aria-expanded="false"')
    body = body.replace(' onClick="{{closeMenu}}"', "")
    body = re.sub(r'<sc-if value="\{\{menuOpen\}\}"[^>]*>', "<div data-menu hidden>", body)
    body = body.replace("</sc-if>", "</div>")
    left = re.findall(r"\{\{[^}]*\}\}|<sc-[a-z]+", body)
    if left:
        sys.exit(f"unsupported editor markup left in {title}: {left[:3]}")
    body = re.sub(r'href="([A-Za-z0-9_-]+)\.dc\.html"', r'href="\1.html"', body)
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{title}</title>\n{helmet.strip()}\n</head>\n<body>\n{body.strip()}\n{MENU_JS}\n</body>\n</html>\n")


LIVE = {  # deployed app only: live Drive panels added to these screens
    "Main": ROOT / "backend" / "live" / "main_live.html",  # case switch and the client's price (Deal overview)
    "Dashboard": ROOT / "backend" / "live" / "dashboard_live.html",
    "Financials": ROOT / "backend" / "live" / "financials_live.html",
    "Repository": ROOT / "backend" / "live" / "repository_live.html",
    "Settings": (ROOT / "backend" / "live" / "compliance_live.html",  # project settings: each deal's AI compliance, as dropdowns
                 ROOT / "backend" / "live" / "audit_live.html"),  # audit log reader (G1a step 6)
}
SOURCES = ROOT / "backend" / "live" / "sources_live.html"  # deployed app only, added to every page
CARRY = ROOT / "backend" / "live" / "carry_live.html"  # deployed app only, first thing on every page: keeps the client's price and the dashboard inputs for the browser tab
SLOT = '<div id="live-slot"></div>'  # where a screen wants its live panel; otherwise it goes last in <main>
REPLACES = {"Settings": "project-settings"}  # screen -> the static section its first live panel takes the place of

LIVE_LINKS = {  # button label -> (workbook kind in projects.json, open in Google Sheets or download). Active on any deal
    "Open comparables sheet": ("comparables", "open"),            # that has the workbook; disabled on one that has none.
    "Download DCF and LBO model": ("valuation-fy2026", "download"),
    "Open DCF and LBO model in Google Sheets": ("valuation-fy2026", "open"),
    "Download the price model": ("model", "download"),
    "Open the price model": ("model", "open"),
    "Export Data Pack": ("data-pack", "download"),
}
CASE_LINKS = {  # button label -> the fixed case the app builds as an Excel model (three statements, DCF, LBO), on any deal with the case
    "Download the base case model": "base",
    "Download the bull case model": "bull",
    "Download the bear case model": "bear",
}
NOT_YET = "Not active yet: approvals, edits and exports of this kind come after gate P1."
TEMPLATE_FILES = {  # Templates screen, deployed app: template name -> the newest file of that template
    "Financial data pack": "/api/workbook/data-pack/open",
    "Comparables sheet": "/api/workbook/comparables/open",
    "Acquisition model": "/api/workbook/acquisition-model/open",
}
NO_TEMPLATE_FILE = ("Seller question and document list", "IC memo")


def _template_links(page: str) -> str:
    """Make each template name on the Templates screen open its file (new tab); say so where there is none yet."""
    cell = 'vertical-align: top">{}</th>'
    for name, href in TEMPLATE_FILES.items():
        page = page.replace(cell.format(name), cell.format(
            f'<a href="{href}" target="_blank" rel="noopener" style="color: #1D4ED8; font-weight: 600">{name}</a>'), 1)
    for name in NO_TEMPLATE_FILE:
        page = page.replace(cell.format(name), cell.format(
            f'{name}<br><span style="font-size: 12px; font-weight: 400; color: #667085">No template file yet</span>'), 1)
    return page


def _wb_url(kind: str, mode: str, deal: str) -> str:
    return f"/api/workbook/{kind}" + ("/open" if mode == "open" else "") + f"?project={deal}"


def _live_button(m: "re.Match", deal: str) -> str:
    style, label = m.group(1), m.group(2)
    if label in LIVE_LINKS:
        kind, mode = LIVE_LINKS[label]
        if kind in REGISTRY["projects"].get(deal, {}).get("workbooks", {}):
            extra = ' target="_blank" rel="noopener"' if mode == "open" else ""
            return (f'<a href="{_wb_url(kind, mode, deal)}"{extra} style="{style}; text-decoration: none; display: inline-flex; '
                    f'align-items: center">{label}</a>')
    if label in CASE_LINKS and CASE_LINKS[label] in _cases(deal):
        return (f'<a href="/api/export/scenario?project={deal}&amp;case={CASE_LINKS[label]}" style="{style}; text-decoration: none; display: inline-flex; '
                f'align-items: center">{label}</a>')
    return f'<button type="button" disabled title="{NOT_YET}" style="{style}; opacity: 0.55; cursor: not-allowed">{label}</button>'


PACKS =sorted(p.parent.name for p in (ROOT / "projects").glob("*/screens")) if not PROJECT else []
sys.path.insert(0, str(ROOT / "tools"))
import app_guide  # noqa: E402  How it works: the feature list, rebuilt from the app on every build
REGISTRY = __import__("json").loads((ROOT / "backend" / "app" / "projects.json").read_text(encoding="utf-8"))  # the one list of deals
PACK_NAMES = {k: (v["name"], v.get("tagline", "Project pack")) for k, v in REGISTRY["projects"].items()}
HOME = PACK_NAMES[REGISTRY["default"]]  # the deal at / (top-level screens)
PACK_LIVE = {"Main", "Financials", "Dashboard"}  # live panels each deal's own screens get, as the top-level deal's do (CLAUDE.md: every deal gets every feature)


def _cur(deal: str) -> str:
    """The deal's currency symbol, from projects.json."""
    return REGISTRY["projects"].get(deal, {}).get("currency", "$")


def _live(path: pathlib.Path, deal: str) -> str:
    """A live panel's markup for one deal: its currency in place of %CUR%, and its workbook links pointing at its own files."""
    text = path.read_text(encoding="utf-8").replace("%CUR%", _cur(deal))
    return re.sub(r'href="/api/workbook/([a-z0-9-]+)(/open)?"',
                  lambda m: f'href="{_wb_url(m.group(1), "open" if m.group(2) else "download", deal)}"', text)


DEALS = ROOT / "backend" / "app" / "deals"  # per-deal answers and dashboard settings (backend/app/sources.py)
DEAL_DASH = ROOT / "backend" / "live" / "deal_dashboard_live.html"  # the dashboard for any deal with settings


def _settings(deal: str) -> dict:
    f = DEALS / f"{deal}.json"
    return __import__("json").loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _cases(deal: str) -> set:
    """The fixed cases the app can build as an Excel model for this deal (backend/app/export_deal.py, export_xlsx.py)."""
    s = _settings(deal)
    return set((s.get("dashboard") or s.get("model") or {}).get("cases", {}))


def _deal_dashboard(deal: str):
    """The deal's dashboard settings as JSON safe inside a script tag, or None if it has none. The three statements and
    buyer returns are for the Excel model only, so they stay off the page."""
    d = _settings(deal).get("dashboard")
    if d:
        d = {k: v for k, v in d.items() if k != "returns"}
        d["cases"] = {c: {k: v for k, v in case.items() if k != "statements"} for c, case in d["cases"].items()}
    return __import__("json").dumps(d, ensure_ascii=False).replace("</", "<\\/") if d else None


def _add_panel(page: str, name: str, deal: str) -> str:
    cfg = _deal_dashboard(deal) if name == "Dashboard" else None
    paths = LIVE.get(name) if not cfg else None
    paths = paths if isinstance(paths, tuple) else (paths,)
    if name in REPLACES and not cfg:  # the live panel stands where the screen's literal version of it is
        rx = re.compile(r'<section id="' + REPLACES[name] + r'".*?</section>', re.S)
        if not rx.search(page):
            sys.exit(f"{name}: no section id={REPLACES[name]} for its live panel")
        page = rx.sub(lambda m: _live(paths[0], deal), page, count=1)
        paths = paths[1:]
        if not paths:
            return page
    panel = _live(DEAL_DASH, deal).replace("%DEAL_DASHBOARD%", cfg) if cfg else "\n".join(_live(x, deal) for x in paths)
    if SLOT in page:
        return page.replace(SLOT, panel, 1)
    return page.replace("</main>", panel + "\n</main>", 1)


def _menu_link(page: str, anchor_href: str, links: list[tuple[str, str, str]]) -> str:
    """Add links after the project menu's entry for `anchor_href`, copying that entry's look."""
    m = re.search(r'<a href="' + re.escape(anchor_href) + r'"([^>]*)><span([^>]*)>[^<]*</span><span([^>]*)>[^<]*</span></a>', page)
    if not m or "data-menu" not in page[: m.start()]:
        return page
    attrs = m.group(1).replace(' aria-current="true"', "").replace(' aria-current="page"', "")
    extra = "".join(f'<a href="{href}"{attrs}><span{m.group(2)}>{name}</span><span{m.group(3)}>{sub}</span></a>'
                    for href, name, sub in links)
    return page[: m.end()] + extra + page[m.end():]


def _pack_page(page: str, pack: str, live: bool, name: str = "") -> str:
    """A project pack page inside the main site: tagged with its project, menu linking to the other projects."""
    page = page.replace("<body>", f'<body data-project="{pack}">', 1)
    page = _menu_link(page, "Main.html", [("../Main.html", HOME[0], HOME[1])])
    nav = re.search(r'<a href="\.\./Main\.html"[^>]*><span[^>]*>' + re.escape(HOME[0]) + r'</span>.*?</a>', page)
    if nav:  # after the other projects: All projects and Deal repository, as on the main screens
        a = re.search(r'<a href="\.\./Main\.html"([^>]*)><span[^>]*>' + re.escape(HOME[0]), page).group(1)
        page = page[: nav.end()] + f'<a href="../Projects.html"{a}>All projects</a><a href="../Repository.html"{a}>Deal repository</a>' + page[nav.end():]
    if live:
        page = page.replace(f'<body data-project="{pack}">', f'<body data-project="{pack}">\n' + _live(CARRY, pack), 1)
        if name in PACK_LIVE:
            page = _add_panel(page, name, pack)
        page = page.replace("</body>", _live(SOURCES, pack) + "\n</body>", 1)
        # the same buttons as the top-level deal's, opening this deal's own workbooks
        page = re.sub(r'<button type="button" style="([^"]*)">([^<]+)</button>', lambda m: _live_button(m, pack), page)
    return page


def _guide(f: pathlib.Path, top: bool) -> str:
    """A screen's source; How it works gets the feature list as the app stands now (tools/app_guide.py)."""
    page = f.read_text(encoding="utf-8")
    if f.name != "HowItWorks.dc.html":
        return page
    return app_guide.render(page, {p.name for p in f.parent.glob("*.dc.html")}, top)


def main():
    live = "--live" in sys.argv   # deployed app: add the live Drive panels
    OUT.mkdir(exist_ok=True)
    files = sorted(SRC.glob("*.dc.html"))
    for f in files:
        name = f.name[: -len(".dc.html")]
        page = convert(_guide(f, True))
        deal = REGISTRY["default"]  # the deal the top-level screens show
        page = page.replace("<body>", f'<body data-project="{deal}">', 1)
        if live:  # every page, before anything else runs: what the reader set on another screen
            page = page.replace(f'<body data-project="{deal}">', f'<body data-project="{deal}">\n' + _live(CARRY, deal), 1)
        if live and name in LIVE:
            page = _add_panel(page, name, deal)
        if live and name == "Templates":
            page = _template_links(page)
        if live:  # every page: sign out, and click any number to see its workpaper cell
            page = page.replace("</body>", _live(SOURCES, deal) + "\n</body>", 1)
        if live:  # buttons that open something real; any other plain button is shown as not active yet
            page = re.sub(r'<button type="button" style="([^"]*)">([^<]+)</button>', lambda m: _live_button(m, deal), page)
        for pack in PACKS:  # every project menu on the main screens links to each pack
            label, sub = PACK_NAMES.get(pack, ("Project " + pack.capitalize(), "Project pack"))
            page = _menu_link(page, "Main.html", [(f"{pack}/Main.html", label, sub)])
        (OUT / f"{name}.html").write_text(page, encoding="utf-8")
    for pack in PACKS:
        out = OUT / pack
        out.mkdir(exist_ok=True)
        for f in sorted((ROOT / "projects" / pack / "screens").glob("*.dc.html")):
            page = _pack_page(convert(_guide(f, False)), pack, live, f.name[: -len(".dc.html")])
            (out / f.name.replace(".dc.html", ".html")).write_text(page, encoding="utf-8")
        (out / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=Main.html">'
                                        f'<title>{pack}</title><a href="Main.html">Open {pack}</a>\n', encoding="utf-8")
    name = "Project " + PROJECT.capitalize() if PROJECT else "M&amp;A Diligence Platform"
    (OUT / "index.html").write_text(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=Main.html"><title>{name}</title><a href="Main.html">Open Deal overview</a>\n', encoding="utf-8")
    if PACKS:
        print("project packs: " + ", ".join(f"{p} -> {OUT.relative_to(ROOT)}/{p}/" for p in PACKS))
    print(f"built {len(files)} screens into {OUT.relative_to(ROOT)}/ — open " + str(OUT.relative_to(ROOT)) + "/index.html")


if __name__ == "__main__":
    main()
