"""The "Everything the app does" section of How it works, kept current from the app itself.

What is derived, so it cannot go stale:
* Where: each screen's name as the menu shows it (tools/deal_nav.py's template, the default deal's menu), or its title.
* Who: the roles that may open the screen (backend/app/access.py SCREENS).
* "deployed app": a feature that uses a live panel (backend/live/) or an /api/ call works only in the deployed app.
* Links: only to screens the deal has; app-wide screens point one level up from a deal's own folder.

What is written by a person: one line per feature, saying what it does (FEATURES below). coverage() lists anything
in the app that no line covers: a screen, a live panel or an /api/ call the screens make. The tests fail on any,
and the build (tools/build_static.py) writes the section into every deal's How it works, so the deployed guide
always matches the app.

    python tools/app_guide.py        # rewrite the section in screens/ and every project pack
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))
sys.path.insert(0, str(ROOT / "tools"))
import access  # noqa: E402
import deal_nav  # noqa: E402

APP_WIDE = ("Projects", "Repository", "Settings", "Templates")  # top-level screens; a deal's folder links one level up
NOT_A_FEATURE = {"HowItWorks"}  # this guide itself

# (group, [(feature, screens, place when no screen, what it does, uses, who when no screen)])
# screens: where it is. uses: the live panels (backend/live/<name>.html) and /api/ calls it needs.
FEATURES = [
    ("Read a deal", [
        ("Switch deals", [], "Project menu at the top left",
         "Pick the deal you are working on. Every deal has the same screens in the same order, with its own figures and files.",
         [], "Everyone"),
        ("Price for each case", ["Main"], "",
         "The indicative price for the base, bull and bear cases, what each case assumes, and how far it is from the client's price.",
         [], ""),
        ("Case switch and client's price", ["Main", "Financials"], "",
         "Choose a case to see its price and forecast. Type the client's price or drag the slider; the chart, the table and "
         "every comparison on each screen follow.",
         ["main_live", "financials_live"], ""),
        ("Where a number comes from", [], "Any screen",
         "Click any underlined number to see its workbook, sheet, cell and formula, whether it is typed or calculated, and the "
         "answer to “why this value” where the team has written one. Open the cell to see it in the workbook.",
         ["sources_live", "api/source"], "Everyone"),
        ("Sources for this screen", [], "Foot of the menu",
         "The files in the deal's shared-drive folder that feed the screen you are on, read live from the Drive. "
         "Check for new files picks up anything just filed.",
         ["sources_live", "api/sources"], "Everyone"),
        ("Evidence labels", ["Evidence"], "",
         "Every figure and claim carries a status (listed further down this page), so a seller claim is never shown as fact.",
         [], ""),
        ("Charts from the tables", ["Financials", "Model"], "",
         "Revenue, EBITDA, cash flow and price charts are drawn from the tables beside them and are checked to match.",
         [], ""),
    ]),
    ("Work the numbers", [
        ("Three scenarios", ["Scenarios"], "",
         "The fixed base, bull and bear cases side by side: what each assumes, its price, and how far it is from the client's "
         "price. They do not change when you move the dashboard.",
         [], ""),
        ("Download the three cases", ["Scenarios"], "",
         "Each fixed case as an Excel model with live formulas: three statements, DCF and LBO, with a sheet of checks against "
         "the workpaper. Also the workbooks behind the cases, to download or open in Google Sheets.",
         ["api/export/scenario", "api/workbook"], ""),
        ("Adjustable dashboard", ["Dashboard"], "",
         "Start from a saved case, then change growth, margins, multiples, method weights, deductions, write-downs and the cash "
         "flow value. Every result updates as you type; click a result to see how it is built.",
         ["dashboard_live", "deal_dashboard_live"], ""),
        ("Your case everywhere", ["Dashboard", "Main"], "",
         "What you set on the dashboard shows as “Your case” on Deal overview, and the client's price you type follows "
         "you from screen to screen. Both stay in this browser tab only: nothing is saved to the Drive, and closing the tab "
         "clears them. Clear your case returns to the workpaper.",
         ["carry_live"], ""),
        ("Download to Excel", ["Dashboard"], "",
         "Your own case as an Excel model with live formulas: three statements, DCF and LBO, built from the inputs on the "
         "screen (its price matches the screen). Also the deal's price workbook and seller data pack.",
         ["api/export/model", "api/workbook"], ""),
        ("Open the workpapers", ["Model", "Comparables"], "",
         "Buttons such as Open the model and Open comparables sheet open this deal's own workbook in Google Sheets, or download "
         "it when it is an Excel file.",
         ["api/workbook"], ""),
        ("Valuation methods and matrices", ["Model"], "",
         "Each method's price, how they are weighted, the price across a range of multiples and cases, and the cash flow value.",
         [], ""),
    ]),
    ("Diligence", [
        ("Documents", ["Documents"], "",
         "What was received, what was built from it, and what is still requested from the seller.",
         [], ""),
        ("Findings by topic", ["Leadership", "Legal", "Geography", "Workforce"], "",
         "Findings with their evidence labels, the risks they raise and the questions still open on each topic.",
         [], ""),
        ("Comparables", ["Comparables"], "",
         "Peers and transactions, with the multiples the price uses.",
         [], ""),
        ("Questions to ask", ["Questions"], "",
         "The open questions for the seller and for the client, in one list.",
         [], ""),
        ("Request tracker", ["Requests"], "",
         "Seller requests and their status. Today a design and the agreed lists; tracking in the app comes after gate P1.",
         [], ""),
        ("Ask the evidence", ["Ask"], "",
         "Questions answered only from the deal's evidence register, with the source shown. Today a design; it waits for its "
         "gate.",
         [], ""),
        ("Gates and approvals", ["Approvals"], "",
         "Each stage passes a named human approval before the next one relies on it.",
         [], ""),
        ("Reports and IC memo", ["Reports"], "",
         "How ready the investment committee memo is, the workpapers produced and the rules for releasing them.",
         [], ""),
        ("Questions and answers", ["QA"], "",
         "Questions a reviewer would ask about the figures, each answered with where it comes from.",
         [], ""),
        ("Source list", ["Sources"], "",
         "Where the market facts come from: each outside source the deal cites, numbered.",
         [], ""),
    ]),
    ("Across deals", [
        ("All projects", ["Projects"], "",
         "Every deal with its status, and recent activity.",
         [], ""),
        ("Deal repository", ["Repository"], "",
         "Deals and their peers analysed the same way: adjustments, risks and price history side by side, and a live "
         "comparison read from the repository workbook: how similarity is worked out (weights and each field's score), "
         "what the closest peers are, and a Worth a look list of statistical leads. Write summary asks the AI model for a "
         "plain-English summary of that comparison and those leads.",
         ["repository_live", "api/repository", "api/inference"], ""),
        ("Templates and checklists", ["Templates"], "",
         "Workpaper templates, file naming, the intake, QoE and gate checklists for starting the next deal.",
         [], ""),
    ]),
    ("Access and records", [
        ("Sign in", [], "Any screen",
         "Sign in with a Google or Microsoft work account. Your role decides what you can do: an administrator "
         "can do everything, including settings; a super user can do the modeling (move the dashboard inputs and the "
         "client's price, download their own case); a user can only view. Roles are set in the organisation's groups, "
         "not in the app. The app stays read-only until gate P1 closes.",
         ["api/me"], "Everyone"),
        ("Settings and access", ["Settings"], "",
         "Workspace settings that apply to every project: the team, the access roles and what each may see, the approval "
         "roles, the AI compliance rule, the providers' terms and how data is handled.",
         [], ""),
        ("Project settings and AI compliance", ["Settings"], "",
         "Pick a project and set where its files are kept, the countries its users sign in from, its personal-information "
         "attestation, privacy impact assessment and data tier, with dropdowns. The page works out at once whether AI may run "
         "on it; Propose this change turns the settings into a pull request. A project that is not compliant gets “AI "
         "compliance is required for …” in place of any AI answer. Every project is treated as real data.",
         ["compliance_live", "api/compliance"], "Administrators"),
        ("Audit log", ["Settings"], "",
         "Who signed in, viewed, downloaded, exported or asked the AI, and when. It never records file contents. Only auditors "
         "can read it.",
         ["audit_live", "api/audit"], "Auditors"),
    ]),
]

START = "<!-- app-guide: written by tools/app_guide.py -->"
END = "<!-- /app-guide -->"
TD = 'style="padding: 10px 8px; vertical-align: top; line-height: 1.45"'


def _all_screens() -> dict:
    """Screen name -> its page text, from screens/ and every project pack (the first copy found)."""
    out = {}
    for folder in [ROOT / "screens", *sorted((ROOT / "projects").glob("*/screens"))]:
        for f in sorted(folder.glob("*.dc.html")):
            out.setdefault(f.name[:-8], f.read_text(encoding="utf-8"))
    return out


def labels() -> dict:
    """Screen name -> the name the default deal's menu gives it (A1-A4 kept), else the screen's own title."""
    out = {}
    for href, num, text in re.findall(r'<a href="([^"]+)\.dc\.html"[^>]*>(?:<span[^>]*>([^<]*)</span>)?([^<]+)</a>',
                                      deal_nav.template()):
        out.setdefault(href, (f"{num} " if num.startswith("A") else "") + text.strip())
    for name, page in _all_screens().items():  # a screen only some deals have: its name in that deal's menu
        for href, text in re.findall(r'<a href="([^"]+)\.dc\.html"[^>]*>([^<]+)</a>', deal_nav.nav_of(page)):
            out.setdefault(href, text.strip())
    for name, page in _all_screens().items():
        if name not in out:
            m = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S) or re.search(r"<title>(.*?)</title>", page, re.S)
            title = re.sub(r"<[^>]+>", "", m.group(1)) if m else name
            out[name] = html.escape(html.unescape(re.split(r" · | — ", title)[0].strip()), quote=False)
    return out


def who(screens: list) -> str:
    roles = set()
    for s in screens:
        roles |= set(access.SCREENS.get(s, ()))
    return "Everyone" if roles >= set(access.ROLES) else \
        ", ".join(sorted(access.ROLE_LABEL[r] for r in roles)) or "Administrators"


def live_uses() -> set:
    """What the deployed app adds: each live panel, and each /api/ call the screens and panels make (route prefix)."""
    found = {f.stem for f in (ROOT / "backend" / "live").glob("*.html")}
    for f in [*(ROOT / "backend" / "live").glob("*.html"), ROOT / "tools" / "build_static.py"]:
        for m in re.findall(r"/api/([a-z_]+)(/[a-z_]+)?", f.read_text(encoding="utf-8")):
            found.add("api/" + m[0] + (m[1] if m[0] in ("export", "repository") and m[1] else ""))
    return found


def coverage() -> list:
    """Anything in the app with no line in FEATURES (or a line naming a screen that no longer exists)."""
    named, used = set(), set()
    for _, items in FEATURES:
        for _, screens, _, _, uses, _ in items:
            named |= set(screens)
            used |= set(uses)
    screens = set(_all_screens()) - NOT_A_FEATURE
    gaps = [f"screen {s} has no line" for s in sorted(screens - named)]
    gaps += [f"line names screen {s}, which no deal has" for s in sorted(named - screens)]
    gaps += [f"{u} has no line" for u in sorted(live_uses() - used) if not any(u.startswith(x + "/") for x in used)]
    return gaps


def _href(screen: str, names: set, top: bool) -> str | None:
    if screen in APP_WIDE and not top:
        return f"../{screen}.html"
    return f"{screen}.dc.html" if f"{screen}.dc.html" in names else None


def section(names: set, top: bool) -> str:
    """The section for a folder holding `names` (top: the default deal's screens/, else a project pack)."""
    lab, rows = labels(), []
    for group, items in FEATURES:
        body = []
        for name, screens, place, what, uses, who_ in items:
            shown = [s for s in screens if _href(s, names, top)]
            if screens and not shown:
                continue  # a screen this deal does not have
            where = " · ".join(f'<a href="{_href(s, names, top)}" style="color: #1D4ED8">{lab[s]}</a>' for s in shown) or place
            whom = who_ or who(shown)
            if uses:
                whom += " · deployed app"
            body.append(f'<tr style="border-top: 1px solid #EEF0F3"><th scope="row" style="padding: 10px 8px; text-align: left; '
                        f'font-weight: 600; vertical-align: top">{name}</th><td {TD}>{where}</td>'
                        f'<td {TD}>{html.escape(what, quote=False)}</td><td {TD}>{whom}</td></tr>')
        if body:
            rows.append(f'<tr style="border-top: 1px solid #E3E6EB; background: #F6F7F9"><th scope="rowgroup" colspan="4" '
                        f'style="padding: 8px; text-align: left; font-weight: 600">{group}</th></tr>')
            rows += body
    return "\n".join([
        START,
        '<section aria-labelledby="all-h" style="background: #FFFFFF; border: 1px solid #E3E6EB; border-radius: 10px; '
        'padding: 18px; display: flex; flex-direction: column; gap: 10px">',
        '<h2 id="all-h" style="margin: 0; font-size: 16px; font-weight: 600">Everything the app does</h2>',
        '<p style="margin: 0; font-size: 13px; color: #475467; line-height: 1.5">Built from the app itself each time it is '
        'published: the screens, who may open them and what needs the online app. “Deployed app” marks what works '
        'only when you are signed in to the app online; the design canvas shows the same screens without it.</p>',
        '<div style="overflow-x: auto">',
        '<table style="width: 100%; border-collapse: collapse; font-size: 13px; min-width: 760px">',
        '<thead><tr style="color: #475467"><th scope="col" style="padding: 8px; font-weight: 600; text-align: left">Feature</th>'
        '<th scope="col" style="padding: 8px; font-weight: 600; text-align: left">Where</th>'
        '<th scope="col" style="padding: 8px; font-weight: 600; text-align: left">What it does</th>'
        '<th scope="col" style="padding: 8px; font-weight: 600; text-align: left">Who</th></tr></thead>',
        "<tbody>", *rows, "</tbody>", "</table>", "</div>", "</section>", END,
    ])


def folders():
    yield ROOT / "screens", True
    for f in sorted((ROOT / "projects").glob("*/screens")):
        if (f / "HowItWorks.dc.html").exists():
            yield f, False


def render(page: str, names: set, top: bool) -> str:
    page = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", page, flags=re.S)
    m = page.index("<main")
    first = re.search(r"<section|<h2", page[m:])  # first block after the title: the guide opens with the feature list
    i = m + first.start() if first else page.index("</main>")
    return page[:i] + section(names, top) + "\n" + page[i:]


def main():
    gaps = coverage()
    for g in gaps:
        print("app_guide: " + g + " (add or fix a line in tools/app_guide.py FEATURES)")
    for folder, top in folders():
        f = folder / "HowItWorks.dc.html"
        names = {p.name for p in folder.glob("*.dc.html")}
        s = f.read_text(encoding="utf-8")
        new = render(s, names, top)
        if new != s:
            f.write_text(new, encoding="utf-8")
            print("wrote", f.relative_to(ROOT))
    sys.exit(1 if gaps else 0)


if __name__ == "__main__":
    main()
