"""Every deal's screens use the default deal's menu: the same modules, order, numbers, names and Appendix.

The template is the <nav> of the default deal's Deal overview (screens/Main.dc.html, the app's default page setup).
For another deal it swaps in that deal's name and tagline (backend/app/projects.json), marks the page being shown,
points app-wide pages (All projects, Deal repository, Settings) at the main site, and adds any screen only that deal
has (for example Q&A, Sources) after Settings. A deal's build calls apply(); tests check every pack matches.

    from deal_nav import apply; apply("intermission", pathlib.Path("projects/intermission/screens"))
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
REG = json.loads((ROOT / "backend" / "app" / "projects.json").read_text(encoding="utf-8"))
APP_WIDE = ("Projects", "Repository", "Settings")  # top-level screens; a deal's own folder does not hold them


def template() -> str:
    s = (ROOT / "screens" / "Main.dc.html").read_text(encoding="utf-8")
    i = s.index("<nav"); j = s.index("</nav>", i) + len("</nav>")
    return s[i:j]


def nav_of(page: str) -> str:
    i = page.index("<nav"); j = page.index("</nav>", i) + len("</nav>")
    return page[i:j]


def render(deal: str, screen: str, names: set, titles: dict) -> str:
    """The menu for one screen (file name, e.g. 'Model.dc.html') of one deal whose folder holds `names`."""
    nav = template()
    home, me = REG["projects"][REG["default"]], REG["projects"][deal]
    nav = nav.replace(home["name"], me["name"]).replace(home["tagline"], me["tagline"])
    for s in APP_WIDE:  # app-wide pages live one level up in the deployed site
        nav = nav.replace(f'href="{s}.dc.html"', f'href="../{s}.html"')
    if REG["default"] != deal:  # the deal's own list is in the deployed menu; the canvas has only this deal
        nav = re.sub(r'<a href="\.\./(Projects|Repository)\.html"[^>]*>[^<]*</a>', "", nav)
    cur = re.search(r'<a href="Main\.dc\.html" aria-current="page" style="([^"]*)">', nav)
    plain = re.search(r'<a href="Documents\.dc\.html" style="([^"]*)">', nav).group(1)
    nav = nav.replace(cur.group(0), f'<a href="Main.dc.html" style="{plain}">')
    settings = re.search(r'<a href="\.\./Settings\.html" style="([^"]*)">[^<]*</a>', nav)
    linked = set(re.findall(r'href="([^"]+\.dc\.html)"', nav))
    extras = sorted(names - linked)
    add = "".join(f'\n<a href="{n}" style="{settings.group(1)}">{titles.get(n, n[:-8])}</a>' for n in extras)
    nav = nav.replace(settings.group(0), settings.group(0) + add)
    for href in re.findall(r'href="([^"]+\.dc\.html)"', nav):  # a module this deal does not have: leave it out
        if href not in names:
            nav = re.sub(r'<a href="' + re.escape(href) + r'"[^>]*>.*?</a>\n?', "", nav)
    here = f'<a href="{screen}" style="{plain}">'
    if here in nav:
        nav = nav.replace(here, f'<a href="{screen}" aria-current="page" style="{cur.group(1)}">', 1)
    else:
        nav = re.sub(r'<a href="' + re.escape(screen) + r'" style="', f'<a href="{screen}" aria-current="page" style="', nav, count=1)
    return nav


def apply(deal: str, folder: pathlib.Path) -> None:
    """Rewrite the menu of every screen in a deal's folder. A screen only this deal has keeps the label its menu gave it."""
    names = {f.name for f in folder.glob("*.dc.html")}
    titles = {}
    for f in folder.glob("*.dc.html"):
        for href, text in re.findall(r'<a href="([^"]+\.dc\.html)"[^>]*>([^<]+)</a>', nav_of(f.read_text(encoding="utf-8"))):
            titles.setdefault(href, text)
    for f in sorted(folder.glob("*.dc.html")):
        page = f.read_text(encoding="utf-8")
        new = page.replace(nav_of(page), render(deal, f.name, names, titles), 1)
        if new != page:
            f.write_text(new, encoding="utf-8")
