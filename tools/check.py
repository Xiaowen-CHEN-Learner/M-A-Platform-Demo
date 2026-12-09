#!/usr/bin/env python3
"""Rule checks for the prototype screens. Runs in CI on every pull request.

    python tools/check.py

Fails (exit 1) when a screen breaks a team rule. It cannot judge whether a
number is right: reviewers still check every new figure against its workpaper.
"""
import html.parser, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "screens"
PACKS = sorted((ROOT / "projects").glob("*/screens"))  # extra projects built from the same tools, one folder each
VOID = {"meta", "link", "br", "img", "input", "hr", "source", "wbr", "area", "col", "embed", "param", "track"}
ALLOWED_HOLES = {"{{toggleMenu}}", "{{menuExpanded}}", "{{menuOpen}}", "{{closeMenu}}", "{{false}}"}
# Re-identification guard: items deliberately excluded from the deal record.
BANNED = [r"EXCLUDED-ITEM-1", r"EXCLUDED-ITEM-2"]  # placeholders: a real deal lists the names it must never show
MENU_JS_RE = re.compile(r"class Component extends DCLogic \{\s*constructor\(props\) \{ super\(props\); this\.state = \{ open: false \}; \}\s*renderVals\(\) \{\s*const open = this\.state\.open;\s*return \{ menuOpen: open, menuExpanded: open \? 'true' : 'false', toggleMenu: \(\) => this\.setState\(\{ open: !open \}\), closeMenu: \(\) => this\.setState\(\{ open: false \}\) \};\s*\}\s*\}", re.S)


# Labels are bold (font-weight 600 or more), app-wide: form labels, field-group titles, table column
# and row headers, and the small caption that names a value (a small span right before a big bold figure).
LABEL_TAG = re.compile(r'<(th|label|legend|dt)\b[^>]*?style="([^"]*)"')
WEAK = re.compile(r'font-weight:\s*(?:normal|[1-5]00)\b')
CAPTION = re.compile(r'<span style="(font-size: 1[0-3]px; color: #[0-9A-Fa-f]{6})">[^<]{1,60}</span>\s*<span style="[^"]*font-size: (?:1[6-9]|[2-4][0-9])px[^"]*font-weight: 700')
LIVE = ROOT / "backend" / "live"


def weak_labels(s):
    """Labels in this markup that are not bold: (tag, style) pairs, then captions."""
    bad = [(t, st) for t, st in LABEL_TAG.findall(s) if WEAK.search(st) or (t != "th" and "font-weight" not in st)]
    return bad + [("caption", m.group(1)) for m in CAPTION.finditer(s)]


# No text smaller than 12px, app-wide: CSS sizes and SVG font-size attributes alike.
MIN_FONT = 12
FONT_SIZE = re.compile(r'font-size:\s*(\d+(?:\.\d+)?)px|font-size="(\d+(?:\.\d+)?)"')


def small_fonts(s):
    """Font sizes in this markup or code below MIN_FONT, as written."""
    return [m.group(0) for m in FONT_SIZE.finditer(s) if float(m.group(1) or m.group(2)) < MIN_FONT]


class Tags(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.stack = []; self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            self.errors.append(f"line {self.getpos()[0]}: </{tag}> does not close <{self.stack[-1][0] if self.stack else '-'}>")


def check_dir(src, problems, label=""):
    """Every rule below applies to the main screens and to each project pack in projects/*/screens."""
    files = sorted(src.glob("*.dc.html"))
    canvas = json.loads((src / "canvas.json").read_text(encoding="utf-8"))
    names = {f.name for f in files}
    for f in files:
        s = f.read_text(encoding="utf-8")
        p = lambda m: problems.append(f"{label}{f.name}: {m}")
        if '<script src="./support.js"></script>' not in s:
            p("missing the support.js head line")
        if "<sc-for" in s:
            p("uses <sc-for>; write rows as literal markup so they stay hand-editable")
        for hole in set(re.findall(r"\{\{[^}]*\}\}", s)) - ALLOWED_HOLES:
            p(f"template hole {hole}: content must be literal text, not script data")
        js = s[s.index("data-dc-script"):]
        if "class Component" in js and not MENU_JS_RE.search(js):
            p("script block changed: it may only hold the project-menu state")
        for fs in sorted(set(small_fonts(s)))[:3]:
            p(f"text smaller than {MIN_FONT}px ({fs}): the smallest text in the app is {MIN_FONT}px")
        for t, st in weak_labels(s)[:3]:
            p(f"<{t}> label is not bold ({st[:60]}): labels use font-weight 600")
        for pat in BANNED:
            if re.search(pat, s, re.I):
                p(f"contains excluded item '{pat}' (re-identification risk)")
        for href in re.findall(r'href="([^"#:]+\.dc\.html)"', s):
            if href not in names:
                p(f"links to missing screen {href}")
        t = Tags(); t.feed(s[s.index("<x-dc>"): s.rindex("</x-dc>") + 7])
        for e in t.errors[:3]:
            p(f"markup: {e}")
        if t.stack:
            p(f"markup: unclosed <{t.stack[-1][0]}> from line {t.stack[-1][1]}")
    boards = set(canvas.get("boards", {}))
    for n in names - boards:
        problems.append(f"{label}canvas.json: {n} has no boards entry")
    for n in boards - names:
        problems.append(f"{label}canvas.json: board {n} has no file")
    if canvas.get("order", [None])[0] != "Main.dc.html":
        problems.append(f"{label}canvas.json: Main.dc.html (Deal overview) must be first in order")
    if canvas.get("launch", {}).get("view") != "canvas":
        problems.append(f"{label}canvas.json: launch view must be 'canvas' (full-window view blocks editing)")
    if canvas.get("pages"):
        problems.append(f"{label}canvas.json: no canvas pages; keep one canvas")
    return len(files)


def main():
    problems = []
    total = check_dir(SRC, problems)
    for pack in PACKS:
        total += check_dir(pack, problems, f"{pack.parent.name}/")
    for f in sorted(LIVE.glob("*.html")):  # the deployed app's live panels follow the same label and text-size rules
        s = f.read_text(encoding="utf-8")
        for t, st in weak_labels(s)[:3]:
            problems.append(f"backend/live/{f.name}: <{t}> label is not bold ({st[:60]}): labels use font-weight 600")
        for fs in sorted(set(small_fonts(s)))[:3]:
            problems.append(f"backend/live/{f.name}: text smaller than {MIN_FONT}px ({fs})")
    for f in sorted([*(ROOT / "tools").glob("*.py"), *(ROOT / "tools" / "charts").glob("*.py")]):  # what writes screens
        if f.name == "check.py":
            continue
        for fs in sorted(set(small_fonts(f.read_text(encoding="utf-8"))))[:3]:
            problems.append(f"tools/{f.relative_to(ROOT / 'tools').as_posix()}: writes text smaller than {MIN_FONT}px ({fs})")
    # Charts drawn from a table must still match it (tools/charts/update_charts.py).
    sys.path.insert(0, str(ROOT / "tools" / "charts"))
    try:
        import update_charts
        for n in update_charts.stale():
            problems.append(f"{n}: a chart no longer matches its table; run python tools/charts/update_charts.py")
    except SystemExit as e:
        problems.append(f"charts: {e}")
    if problems:
        print("\n".join(problems)); sys.exit(1)
    print(f"ok: {total} screens pass")


if __name__ == "__main__":
    main()
