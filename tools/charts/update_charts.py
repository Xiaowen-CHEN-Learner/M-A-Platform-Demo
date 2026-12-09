#!/usr/bin/env python3
"""Keep the hand-drawn charts in step with the tables they summarize.

    python tools/charts/update_charts.py          # redraw every chart from its table
    python tools/charts/update_charts.py --check  # report charts that no longer match (CI)

Charts are literal SVG inside the screens, so they do not read the tables by
themselves. This script reads each source table, redraws the chart's SVG and
summary text, and writes them back. tools/check.py runs it with --check on every
pull request: if someone changes a table and not its chart, the check fails and
says which chart to redraw.

Charts covered
- Valuation & model "Price range by method" (ff) and Deal overview "Our price"
  bar (ffm): from the "Indicative price by case" table on Valuation & model.
- Reputation & geography map markers: from the "Competitors by region" table.
- Project Intermission: the price range chart and the Deal overview price bar from the Model's "Range by method"
  table; the Financials revenue and EBITDA bars from their table; the Evidence box-office bars; the map markers.


Fixed inputs that are not in a table are set below with their source.
Standard library only, so it runs in CI and on any teammate's machine.
"""
import html, math, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREENS = ROOT / "screens"

# Published adviser range for small, installation-led HVAC service firms
# (Comparables screen, "Published EBITDA ranges", secondary_report).
ADVISER_LOW, ADVISER_HIGH = 3.5, 5.0

HALO = "paint-order: stroke; stroke: #FFFFFF; stroke-width: 4px; stroke-linejoin: round"
MONO = "font-family: 'IBM Plex Mono', monospace"


# ---------- reading tables ----------

def _text(cell):
    return html.unescape(re.sub(r"<[^>]+>", "", cell)).strip()


def table_rows(screen, section_id):
    """Rows of the first table in the section labelled by section_id, as lists of cell text."""
    s = screen
    i = s.index(f'aria-labelledby="{section_id}"')
    t = s[i:s.index("</table>", i)]
    rows = []
    for r in re.findall(r"<tr\b.*?</tr>", t, re.S)[1:]:
        rows.append([_text(c) for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", r, re.S)])
    return rows


def table_head(screen, section_id):
    """Column headings of the first table in the section labelled by section_id."""
    i = screen.index(f'aria-labelledby="{section_id}"')
    t = screen[i:screen.index("</table>", i)]
    first = re.search(r"<tr\b.*?</tr>", t, re.S).group(0)
    return [_text(c) for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", first, re.S)]


def number(txt):
    v = txt.replace(",", "").strip()
    neg = v.startswith("(") and v.endswith(")")
    v = float(v.strip("()"))
    return -v if neg else v


def money(v):
    return f"({-v:,.0f})" if v < 0 else f"{v:,.0f}"


def row(rows, label):
    for r in rows:
        if r and r[0] == label:
            return r
    raise SystemExit(f"update_charts: row '{label}' not found in the Indicative price by case table")


# ---------- football field ----------

def price_inputs():
    model = (SCREENS / "Model.dc.html").read_text(encoding="utf-8")
    fin = (SCREENS / "Financials.dc.html").read_text(encoding="utf-8")
    rows = table_rows(model, "price-h")
    cases = lambda label: [number(x) for x in row(rows, label)[1:4]]  # base, bull, bear
    mult = lambda label: re.search(r"([\d.]+)x", row(rows, label)[4]).group(1)
    nd = number(re.search(r"net debt of ([\d,]+)", row(rows, "Equity value by EV/EBITDA")[4]).group(1))
    # Latest actual year: the last column of the combined income statement whose heading is a plain year, not "(Est)".
    head = table_head(fin, "s1-h")
    last = max(i for i, h in enumerate(head) if re.fullmatch(r"FY\d{4}", h))
    inc = table_rows(fin, "s1-h")
    ebitda_actual = number([r for r in inc if r[0].startswith("Combined EBITDA · incl.")][0][last])
    # Forward year the multiples apply to: named in the "Forward revenue · FY…" row.
    fwd = [r[0] for r in rows if r and r[0].startswith("Forward revenue · ")][0].split("·")[1].strip()
    return {
        "price": cases("Indicative price · equity value"),
        "pe": cases("Equity value by P/E"), "pe_x": mult("Equity value by P/E"),
        "ps": cases("Equity value by P/S"), "ps_x": mult("Equity value by P/S"),
        "ev": cases("Equity value by EV/EBITDA"), "ev_x": mult("Enterprise value by EV/EBITDA"),
        "client": cases("Client's indicative price")[0],
        "net_debt": nd, "ebitda_actual": ebitda_actual, "actual_year": head[last], "fwd": fwd,
    }


def _axis_max(values):
    top = max(values)
    step = 200_000 if top <= 1_200_000 else 500_000
    axis = math.ceil(top / step) * step
    if top / axis > 0.97:  # leave room for the end label
        axis += step
    return axis, step


def _client_line(a, xc, top, h, client):
    a(f'<path d="M{xc:.0f} {top - 22}V{h - 30}" style="stroke: #9A3412; stroke-width: 2; stroke-dasharray: 5 4"></path>')
    a(f'<text x="{xc + 6:.0f}" y="{top - 12}" style="font-size: 12px; font-weight: 600; fill: #9A3412; {HALO}">Client\'s price · {money(client)}</text>')


def ff_svg(rows, client, tid, title, desc, tags=False, left=250, width=960, row_h=62, top=44, axis=None, line_first=False):
    """axis: optional function from the values to (axis max, step). line_first draws the client line under the labels."""
    maxv, step = (axis or _axis_max)([r[4] for r in rows] + [client])
    # Room for the labels at the 12px minimum: the label column is never narrower than its longest name or subtitle
    # plus the low-end figure drawn just left of a bar (estimated widths: 13px bold, 12px text, 12px mono).
    words = max(max(len(html.unescape(n)) * 7.8, len(html.unescape(s)) * 6.6) for n, s, *_ in rows)
    figure = max(len(("Bear " if tags else "") + money(r[2])) for r in rows) * 7.3 + 6
    left = max(left, math.ceil((words + 12 + figure) / 10) * 10)
    plot_w = width - left - 36
    X = lambda v: left + max(v, 0) / maxv * plot_w
    h = top + row_h * len(rows) + 34
    S = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" aria-labelledby="{tid}-t {tid}-d" style="display: block; height: auto; min-width: 640px; font-family: Inter, system-ui, sans-serif">',
         f'<title id="{tid}-t">{title}</title>', f'<desc id="{tid}-d">{desc}</desc>']
    a = S.append
    for v in range(0, maxv + 1, step):
        x = X(v)
        a(f'<path d="M{x:.0f} {top - 8}V{h - 30}" style="stroke: #EEF0F3; stroke-width: 1"></path>')
        lab = "0" if v == 0 else f"{v // 1000:,}k"
        a(f'<text x="{x:.0f}" y="{h - 12}" text-anchor="middle" style="font-size: 12px; fill: #475467; {MONO}">{lab}</text>')
    if line_first:
        _client_line(a, X(client), top, h, client)
    labels = []  # figures on the bars: drawn after the client's line unless line_first, so the line never runs through a number
    for i, (name, sub, lo, base, hi, kind) in enumerate(rows):
        cy = top + row_h * i + row_h / 2
        t = a if line_first else labels.append
        a(f'<text x="0" y="{cy - 2:.0f}" style="font-size: 13px; font-weight: {700 if kind == "price" else 600}; fill: #101828">{name}</text>')
        a(f'<text x="0" y="{cy + 14:.0f}" style="font-size: 12px; fill: #475467">{sub}</text>')
        fill, stroke = {"price": ("#1D4ED8", "#1D4ED8"), "adviser": ("#FFFFFF", "#98A2B3")}.get(kind, ("#E8EEFC", "#1D4ED8"))
        x0, x1 = X(lo), X(hi)
        dash = "; stroke-dasharray: 4 3" if kind == "adviser" else ""
        a(f'<rect x="{x0:.0f}" y="{cy - 9:.0f}" width="{x1 - x0:.0f}" height="18" rx="3" style="fill: {fill}; stroke: {stroke}; stroke-width: 1.5{dash}"></rect>')
        t(f'<text x="{x0 - 6:.0f}" y="{cy + 4:.0f}" text-anchor="end" style="font-size: 12px; fill: #475467; {MONO}; {HALO}">{"Bear " if tags else ""}{money(lo)}</text>')
        t(f'<text x="{x1 + 6:.0f}" y="{cy + 4:.0f}" style="font-size: 12px; fill: #475467; {MONO}; {HALO}">{"Bull " if tags else ""}{money(hi)}</text>')
        if base is not None:
            xb = X(base)
            a(f'<path d="M{xb:.0f} {cy - 13:.0f}V{cy + 13:.0f}" style="stroke: #101828; stroke-width: 3"></path>')
            if kind == "price":
                a(f'<path d="M{xb:.0f} {cy - 9:.0f}V{cy + 9:.0f}" style="stroke: #FFFFFF; stroke-width: 1.5"></path>')
            t(f'<text x="{xb:.0f}" y="{cy - 17:.0f}" text-anchor="middle" style="font-size: 12px; font-weight: 700; fill: #101828; {MONO}; {HALO}">{"Base " if tags else ""}{money(base)}</text>')
    if not line_first:
        xc = X(client)
        a(f'<path d="M{xc:.0f} {top - 22}V{h - 30}" style="stroke: #9A3412; stroke-width: 2; stroke-dasharray: 5 4"></path>')
        S.extend(labels)
        a(f'<text x="{xc + 6:.0f}" y="{top - 12}" style="font-size: 12px; font-weight: 600; fill: #9A3412; {HALO}">Client\'s price · {money(client)}</text>')
    a("</svg>")
    return "\n".join(S)


def _lst(a):
    return "".join(a) if len(a) < 2 else ", ".join(a[:-1]) + " and " + a[-1]


def range_sentence(noun, price, items):
    """Where the client's price (or offer) sits against each method's range. items: [(short name, low, high)].
    carry_live.html builds the same sentence again in the browser when the reader types another price."""
    pos = {"below": [], "inside": [], "above": []}
    for name, lo, hi in items:
        pos["below" if price < lo else "above" if price > hi else "inside"].append(name)
    return f"The client\u2019s {noun} is " + _lst([f"{k} the {_lst(v)} {'ranges' if len(v) > 1 else 'range'}" for k, v in pos.items() if v])


def range_span(noun, price, items):
    """The sentence as a span the browser can redo: the ranges come from the table, written here, never typed."""
    attr = ";".join(f"{n}|{round(lo)}|{round(hi)}" for n, lo, hi in items)
    return (f'<span data-cp="range" data-noun="{noun}" data-wp="{round(price)}" data-ranges="{html.escape(attr)}">'
            f'{html.escape(range_sentence(noun, price, items), quote=False)}</span>')


def football_field():
    d = price_inputs()
    bear_bull = lambda c: (min(c[2], c[1]), c[0], max(c[2], c[1]))  # lo, base, hi
    adv = (ADVISER_LOW * d["ebitda_actual"] - d["net_debt"], ADVISER_HIGH * d["ebitda_actual"] - d["net_debt"])
    fmt_x = lambda v: f"{float(v):.1f}x"
    rows = [
        ("Indicative price", "Equal-weighted average of the three", *bear_bull(d["price"]), "price"),
        ("P/E", f"{d['pe_x']}x {d['fwd']} net income", *bear_bull(d["pe"]), "method"),
        ("P/S", f"{d['ps_x']}x {d['fwd']} revenue", *bear_bull(d["ps"]), "method"),
        ("EV/EBITDA", f"{d['ev_x']}x {d['fwd']} EBITDA, less net debt", *bear_bull(d["ev"]), "method"),
        ("Adviser range", f"{fmt_x(ADVISER_LOW)} to {fmt_x(ADVISER_HIGH)} {d['actual_year']} EBITDA, less net debt", adv[0], None, adv[1], "adviser"),
    ]
    c = d["client"]
    items = [(IM_SHORT.get(r[0], r[0]), r[2], r[4]) for r in rows]
    parts = []
    for r in rows:
        txt = f"{r[0]} {money(r[2])} to {money(r[4])}"
        parts.append(txt + (f", base {money(r[3])}" if r[3] is not None else ""))
    desc = ("Equity value ranges from bear to bull case, with the base case marked. " + ". ".join(parts) +
            f". {range_sentence('price', c, items)}.")
    full = ff_svg(rows, c, "ff", "Price range by method: bear to bull case, equity value, C$", desc)
    summary = ("Each bar runs from the bear case to the bull case for 100% of DEF + UVW. "
               + range_span("price", c, items) + ".")

    lo, base, hi = bear_bull(d["price"])
    sdesc = (f"Our price ranges from {money(lo)} in the bear case to {money(hi)} in the bull case, "
             f"with the base case at {money(base)}. The client's price is {money(c)}.")
    small = ff_svg([("Our price", "Bear to bull · base marked", lo, base, hi, "price")], c, "ffm",
                   "Our price range against the client's price, equity value, C$", sdesc, tags=True, left=170)
    return full, summary, small


# ---------- map markers ----------

LON0, LON1, LAT0, LAT1, MAP_W = -126.0, -100.0, 45.2, 60.2, 900
COS = math.cos(math.radians(52.7))
K = MAP_W / ((LON1 - LON0) * COS)
# One entry per row of "Competitors by region": marker centre (lon, lat) and label placement.
REGION_PLACES = {
    "Calgary and area": (-114.50, 51.70, "end", -28, -2),
    "Edmonton and area": (-113.49, 53.55, "start", 22, -2),
    "Red Deer / Central Alberta": (-113.60, 52.40, "start", 20, 4),
    "Lethbridge / Southern Alberta": (-112.84, 49.69, "start", 20, 18),
    "Grande Prairie / Peace Country": (-118.80, 55.17, "start", 20, -12),
    "Fort McMurray / Wood Buffalo": (-111.38, 56.73, "end", -18, 4),
    # Neighbouring US states: each marker at the area's main centre (city), never at a firm.
    "Northern Montana": (-111.30, 47.50, "start", 18, 4),       # Great Falls
    "Western Montana": (-114.00, 46.87, "start", 22, 18),       # Missoula
    "Idaho Panhandle": (-116.55, 48.28, "end", -18, -12),       # Sandpoint
    "Eastern Washington": (-117.43, 47.66, "end", -18, 16),     # Spokane
    "Southern Montana": (-108.50, 45.78, "start", 16, -12),     # Billings
}
CLIENT_LONLAT = (-114.07, 51.00)  # Building Controls Company, Calgary (client profile)


def xy(lon, lat):
    return (lon - LON0) * COS * K, (LAT1 - lat) * K


def region_id(name):
    """Anchor id of a region's block in "Peer profiles by region", e.g. r-edmonton-and-area."""
    a = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return "r-" + re.sub(r"[^a-z0-9]+", "-", a).strip("-")


def profile_count(geo, rid):
    """Peer rows in the region's profile block, or None if the block is missing."""
    m = re.search(rf'<div id="{rid}".*?</table>', geo, re.S)
    if not m:
        return None
    return len(re.findall(r'<tr style="border-top', m.group(0)))


def map_markers():
    geo = (SCREENS / "Geography.dc.html").read_text(encoding="utf-8")
    regions = []
    for r in table_rows(geo, "s3-h"):
        name, peers = r[0], r[1]
        names = [p.strip() for p in peers.split(",") if p.strip()]
        n = len(names)
        if name not in REGION_PLACES:
            raise SystemExit(f"update_charts: region '{name}' has no map position; add it to REGION_PLACES in tools/charts/update_charts.py")
        rid = region_id(name)
        found = profile_count(geo, rid)
        if found is None:
            raise SystemExit(f"update_charts: region '{name}' has no block <div id=\"{rid}\"> in \"Peer profiles by region\"")
        if found != n:
            raise SystemExit(f"update_charts: region '{name}' lists {n} peers but its profile block has {found} rows")
        regions.append((name, n, names, rid))
    S = []
    a = S.append
    cx, cy = xy(*CLIENT_LONLAT)
    # The hover label sits inside the square: a nested <g> would end the markers group early.
    a(f'<rect x="{cx-7:.0f}" y="{cy-7:.0f}" width="14" height="14" rx="2" style="fill: #101828; stroke: #FFFFFF; stroke-width: 2"><title>Building Controls Company · client base, Calgary (client profile)</title></rect>')
    a(f'<text x="{cx:.0f}" y="{cy+26:.0f}" text-anchor="middle" style="font-size: 13px; font-weight: 600; fill: #101828; {HALO}">Building Controls Company</text>')
    a(f'<text x="{cx:.0f}" y="{cy+42:.0f}" text-anchor="middle" style="font-size: 12px; font-weight: 600; fill: #475467; {HALO}">Client base · Calgary</text>')
    for name, n, names, rid in regions:
        lon, lat, anchor, dx, dy = REGION_PLACES[name]
        x, y = xy(lon, lat)
        tip = f"{name} · {n} peer{'s' if n != 1 else ''}: {', '.join(names)}. Click to see their profiles."
        a(f'<a href="#{rid}" style="cursor: pointer">')
        a(f'<title>{html.escape(tip, quote=False)}</title>')
        a(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{11 + 2 * min(n, 8)}" style="fill: #1D4ED8; fill-opacity: 0.9; stroke: #FFFFFF; stroke-width: 2"></circle>')
        a(f'<text x="{x:.0f}" y="{y + 5:.0f}" text-anchor="middle" style="font-size: 14px; font-weight: 700; fill: #FFFFFF; {MONO}">{n}</text>')
        a(f'<text x="{x + dx:.0f}" y="{y + dy + 5:.0f}" text-anchor="{anchor}" style="font-size: 13px; font-weight: 600; fill: #344054; {HALO}">{html.escape(name, quote=False)}</text>')
        a('</a>')
    listed = "; ".join(f"{name.replace(' / ', ' and ')} {n}" for name, n, _, _ in regions)
    desc = ("Alberta and the neighbouring US states. "
            "Alberta is shaded as the target's claimed territory; the target itself is not placed. "
            "A dark square marks Building Controls Company in Calgary. "
            f"Blue circles mark the {len(regions)} competitor regions from the table below, with the number of peers listed: {listed}. "
            "Each circle links to that region's peer profiles below the map.")
    return "\n".join(S), desc


# ---------- project packs ----------

PACKS = {"intermission": ROOT / "projects" / "intermission" / "screens"}
BLUE, TEAL = "#1D4ED8", "#0F766E"
# Region boxes on the schematic map in Intermission's Reputation & geography screen: x, y, width, height.
IM_REGIONS = {
    "Northern NJ": (40, 60, 210, 130), "Westchester": (290, 20, 200, 110), "New York City": (270, 150, 130, 100),
    "Long Island": (420, 170, 120, 90), "Central NJ": (60, 240, 220, 120),
}
IM_SHORT = {"Indicative price": "indicative price", "DCF": "DCF", "EV / EBITDA": "EV/EBITDA", "Per screen": "per-screen", "Adviser range": "adviser"}


def _plain(txt):
    """Cell text to a float: whole dollars, plain decimals, or 'None' for no value."""
    t = txt.strip()
    return None if t.lower() in ("none", "") else number(t)


def _nice_step(v):
    e = 10 ** math.floor(math.log10(v)); f = v / e
    return (1 if f <= 1 else 2 if f <= 2 else 2.5 if f <= 2.5 else 5 if f <= 5 else 10) * e


def _tidy(x):
    return (f"{x:.2f}").rstrip("0").rstrip(".")


def bars_svg(key, title, desc, labels, vals, dim, color, axis, value, w=640, h=230):
    """One-series vertical bar chart. axis/value format a number for the y axis and the bar label."""
    pl, pr, pt, pb = 58, 12, 28, 30
    mn, mx = min(vals + [0]), max(vals + [1])
    step = _nice_step((mx - mn) / 4)
    lo, hi = math.floor(mn / step) * step, math.ceil(mx / step) * step
    rng = hi - lo
    pw, ph = w - pl - pr, h - pt - pb
    Y = lambda v: pt + ph - (v - lo) / rng * ph
    S = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-labelledby="c-{key}-t c-{key}-d" style="display: block; height: auto; min-width: 560px; max-width: 720px; font-family: Inter, system-ui, sans-serif">',
         f'<title id="c-{key}-t">{html.escape(title, quote=False)}</title>', f'<desc id="c-{key}-d">{html.escape(desc, quote=False)}</desc>']
    a = S.append
    for i in range(int(round(rng / step)) + 1):
        tv = lo + step * i; ty = Y(tv)
        a(f'<path d="M{pl} {ty:.0f}H{w - pr}" style="stroke: #EEF0F3; stroke-width: 1"></path>')
        a(f'<text x="{pl - 6}" y="{ty + 4:.0f}" text-anchor="end" style="font-size: 12px; fill: #475467; {MONO}">{axis(tv)}</text>')
    gw = pw / len(labels); bw = min(46, gw * 0.72)
    for i, (lab, v) in enumerate(zip(labels, vals)):
        gx = pl + gw * i + gw / 2; bx = gx - bw / 2; y0, y1 = Y(max(v, 0)), Y(min(v, 0))
        a(f'<text x="{gx:.0f}" y="{h - 10}" text-anchor="middle" style="font-size: 12px; fill: #475467; {MONO}">{html.escape(lab, quote=False)}</text>')
        op = "; fill-opacity: 0.5" if dim[i] else ""
        a(f'<rect x="{bx:.0f}" y="{y0:.0f}" width="{bw - 3:.0f}" height="{max(1, y1 - y0):.0f}" rx="2" style="fill: {color}{op}"></rect>')
        if len(labels) <= 8:
            a(f'<text x="{bx + (bw - 3) / 2:.0f}" y="{y0 - 5:.0f}" text-anchor="middle" style="font-size: 12px; font-weight: 600; fill: #101828; {MONO}; {HALO}">{value(v)}</text>')
    a("</svg>")
    return "\n".join(S)


def _usd(v): return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"
def _musd(v): return f"-${_tidy(-v / 1e6)}M" if v < 0 else f"${_tidy(v / 1e6)}M"


def im_bar_charts(screen_name, text):
    """(svg, key) pairs for the bar charts on one Intermission screen, read from their tables."""
    out = []
    if screen_name == "Evidence.dc.html":
        rows = table_rows(text, "ch-box-h")
        labels = [r[0] for r in rows]; vals = [number(r[1]) for r in rows]; dim = [r[2] != "Actual" for r in rows]
        desc = "US domestic box office in billions of dollars: " + ", ".join(f"{l} {v:.1f}" for l, v in zip(labels, vals)) + "."
        out.append(("box", bars_svg("box", "US domestic box office, billions of dollars", desc, labels, vals, dim, BLUE, lambda v: f"${v:.0f}B", lambda v: f"${v:.1f}B", w=520, h=230)))
    elif screen_name == "Financials.dc.html":
        rows = table_rows(text, "ch-rev-h")
        labels = [r[0].replace("FY20", "FY") for r in rows]; dim = [r[3] != "Actual" for r in rows]
        for key, col, color, name in (("rev", 1, BLUE, "Revenue"), ("ebitda", 2, TEAL, "Adjusted EBITDA")):
            vals = [number(r[col]) for r in rows]
            desc = f"{name} in millions of dollars: " + ", ".join(f"{l} {v / 1e6:.2f}" for l, v in zip(labels, vals)) + ". Forecast years are shaded."
            out.append((key, bars_svg(key, f"{name} by year, dollars", desc, labels, vals, dim, color, _musd, lambda v: f"{v / 1e6:.2f}")))
    return out


def _im_axis(values):
    top = max(values); axis = math.ceil(top / 1_000_000) * 1_000_000
    return (axis + 1_000_000 if top / axis > 0.9 else axis), 1_000_000


def im_range_items(text):
    """(offer, [(short name, low, high)]) from the Intermission Model's "Range by method" table."""
    rows = table_rows(text, "ch-ff-h")
    offer = number(rows[-1][2])
    return offer, [(IM_SHORT.get(r[0], r[0]), number(r[1]), number(r[3])) for r in rows[:-1]]


def im_return_inputs(text):
    """What the Deal overview's one-line return needs, read from the Model's returns table and its printed funding and hold:
    base-case exit equity at the 5.0x exit, the extra funding and the hold in years."""
    rows = table_rows(text, "ret-h")
    base = [r for r in rows if r[0] == "5.0x"][0]
    cpk = lambda k: number(_text(re.search(rf'<span data-cpk="{k}"[^>]*>(.*?)</span>', text, re.S).group(1)).replace("$", ""))
    return {"exit": number(base[1]), "fund": cpk("fund"), "hold": cpk("hold")}


def im_football(text):
    rows = table_rows(text, "ch-ff-h")
    offer = number(rows[-1][2]); methods = rows[:-1]
    chart = []
    for r in methods:
        kind = "price" if r[0] == "Indicative price" else "adviser" if r[0] == "Adviser range" else "method"
        chart.append((r[0], r[4], number(r[1]), _plain(r[2]), number(r[3]), kind))
    items = [(IM_SHORT.get(r[0], r[0]), r[2], r[4]) for r in chart]
    sentence = range_sentence("offer", offer, items)
    parts = [f"{r[0]} {money(r[2])} to {money(r[4])}" + (f", base {money(r[3])}" if r[3] is not None else "") for r in chart]
    desc = ("Equity value by method, low to high, with the base case marked. " + ". ".join(parts) + f". {sentence}.")
    svg = ff_svg(chart, offer, "c-ff", "Price range by method, equity value, dollars", desc, left=400, axis=_im_axis, line_first=True)
    summary = ("Each bar runs from the low to the high value for 100% of ABC Cinemas, and the dark mark is the base case. "
               + range_span("offer", offer, items) + ".")
    return svg, summary


def im_price_bar(model_text):
    """Deal overview: our price, bear to bull, against the client's offer, from the Model's "Range by method" table."""
    rows = table_rows(model_text, "ch-ff-h")
    offer = number(rows[-1][2])
    r = [x for x in rows if x[0] == "Indicative price"][0]
    lo, base, hi = number(r[1]), number(r[2]), number(r[3])
    desc = (f"Our price ranges from {money(lo)} in the bear case to {money(hi)} in the bull case, with the base case at {money(base)}. "
            f"The client's offer is {money(offer)}.")
    return ff_svg([("Our price", "Bear to bull · base marked", lo, base, hi, "price")], offer, "c-ffm",
                  "Our price range against the client's offer, equity value, dollars", desc, tags=True, left=170, axis=_im_axis)


def im_map(text):
    rows = table_rows(text, "s3-h")
    S = []; a = S.append; listed = []
    for name, peers, site in rows:
        if name not in IM_REGIONS:
            raise SystemExit(f"update_charts: region '{name}' has no box on the map; add it to IM_REGIONS in tools/charts/update_charts.py")
        x, y, w, h = IM_REGIONS[name]
        ps = [p.strip() for p in peers.split(",") if p.strip() and p.strip() != "None"]
        for i, p in enumerate(ps):
            cx = x + 22 + i * 26
            a(f'<circle cx="{cx}" cy="{y + h - 24}" r="8" style="fill: #3B6FE0"></circle>')
            a(f'<text x="{cx}" y="{y + h - 6}" text-anchor="middle" style="font-size: 12px; font-weight: 600; fill: #475467">{html.escape(p.replace("Peer ", "P"), quote=False)}</text>')
        if site != "None":
            a(f'<rect x="{x + w - 40}" y="{y + 12}" width="26" height="26" rx="5" style="fill: #B91C1C"></rect>')
            a(f'<text x="{x + w - 27}" y="{y + 55}" text-anchor="middle" style="font-size: 12px; font-weight: 600; fill: #B91C1C">{html.escape(site.replace("ABC ", ""), quote=False)}</text>')
        listed.append(f"{name} has {len(ps)} {'peer' if len(ps) == 1 else 'peers'}" + (f" and ABC site {site.replace('ABC ', '')}" if site != "None" else " and no ABC site"))
    desc = "Schematic map, not geographic. Red squares mark ABC sites and blue circles mark the fictional peers. " + ". ".join(listed) + "."
    return "\n".join(S), desc


def pack_render(pack_dir):
    out = {}
    for f in sorted(pack_dir.glob("*.dc.html")):
        s = f.read_text(encoding="utf-8")
        for key, svg in im_bar_charts(f.name, s):
            s = _sub(s, rf'<svg viewBox="[^"]*" width="100%" role="img" aria-labelledby="c-{key}-t c-{key}-d".*?</svg>', svg, f"the {key} chart in {f.name}")
        if f.name == "Main.dc.html":
            model_text = (pack_dir / "Model.dc.html").read_text(encoding="utf-8")
            s = _sub(s, r'<svg viewBox="[^"]*" width="100%" role="img" aria-labelledby="c-ffm-t c-ffm-d".*?</svg>',
                     im_price_bar(model_text), "the Intermission price bar")
            r = im_return_inputs(model_text)
            s = re.sub(r'(<span data-cp="(?:moic|irr)" data-case="base") data-exit="[^"]*" data-fund="[^"]*" data-hold="[^"]*"',
                       lambda m: f'{m.group(1)} data-exit="{r["exit"]:.0f}" data-fund="{r["fund"]:.0f}" data-hold="{r["hold"]:.0f}"', s)
        if f.name == "Model.dc.html":
            svg, summary = im_football(s)
            s = _sub(s, r'<svg viewBox="[^"]*" width="100%" role="img" aria-labelledby="c-ff-t c-ff-d".*?</svg>', svg, "the Intermission price range chart")
            s = _sub(s, r'(<p id="ff-summary"[^>]*>).*?(</p>)', lambda_join(r'<p id="ff-summary"', s, summary), "the Intermission chart summary (p#ff-summary)")
        if f.name == "QA.dc.html" and 'data-cp="range"' in s:   # the answer to "how does the offer compare?" follows the same table
            offer, items = im_range_items((pack_dir / "Model.dc.html").read_text(encoding="utf-8"))
            s = _sub(s, r'<span data-cp="range"[^>]*>.*?</span>', range_span("offer", offer, items), "the range sentence in the Intermission QA screen")
        if f.name == "Geography.dc.html":
            markers, desc = im_map(s)
            s = _sub(s, r'<desc id="map-d">.*?</desc>', f'<desc id="map-d">{html.escape(desc, quote=False)}</desc>', "the Intermission map description")
            s = _sub(s, r'<g id="map-markers">.*?</g>', f'<g id="map-markers">\n{markers}\n</g>', "the Intermission map markers group")
        out[f.relative_to(ROOT).as_posix()] = s
    return out


# ---------- applying ----------

def _sub(text, pattern, new, what):
    m = re.search(pattern, text, re.S)
    if not m:
        raise SystemExit(f"update_charts: could not find {what}")
    return text[:m.start()] + new + text[m.end():]


def render():
    """Return {screen file: new text} with every chart redrawn from its table."""
    full, summary, small = football_field()
    markers, map_desc = map_markers()
    out = {}
    s = (SCREENS / "Model.dc.html").read_text(encoding="utf-8")
    s = _sub(s, r'<svg viewBox="[^"]*" width="100%" role="img" aria-labelledby="ff-t ff-d".*?</svg>', full, "the Model price range chart")
    s = _sub(s, r'(<p id="ff-summary"[^>]*>).*?(</p>)', lambda_join(r'<p id="ff-summary"', s, summary), "the Model chart summary (p#ff-summary)")
    out["screens/Model.dc.html"] = s
    s = (SCREENS / "Main.dc.html").read_text(encoding="utf-8")
    s = _sub(s, r'<svg viewBox="[^"]*" width="100%" role="img" aria-labelledby="ffm-t ffm-d".*?</svg>', small, "the Deal overview price bar")
    out["screens/Main.dc.html"] = s
    s = (SCREENS / "Geography.dc.html").read_text(encoding="utf-8")
    s = _sub(s, r'<desc id="map-d">.*?</desc>', f'<desc id="map-d">{html.escape(map_desc, quote=False)}</desc>', "the map description")
    s = _sub(s, r'<g id="map-markers">.*?</g>', f'<g id="map-markers">\n{markers}\n</g>', "the map markers group (g#map-markers)")
    out["screens/Geography.dc.html"] = s
    for pack_dir in PACKS.values():
        if pack_dir.is_dir():
            out.update(pack_render(pack_dir))
    return out


def lambda_join(tag_start, text, body):
    """Keep the <p id=...> opening tag as written and replace only its content. `body` is HTML: escape any text in it
    before it gets here (range_span does)."""
    m = re.search(tag_start + r'[^>]*>', text)
    return m.group(0) + body + "</p>"


def stale():
    """Screens whose charts no longer match their tables."""
    return [name for name, new in render().items()
            if (ROOT / name).read_text(encoding="utf-8") != new]


def main():
    if "--check" in sys.argv[1:]:
        bad = stale()
        if bad:
            print("Charts out of date in: " + ", ".join(bad) + ". Run: python tools/charts/update_charts.py")
            sys.exit(1)
        print("ok: charts match their tables")
        return
    changed = 0
    for name, new in render().items():
        p = ROOT / name
        if p.read_text(encoding="utf-8") != new:
            p.write_text(new, encoding="utf-8"); changed += 1
            print(f"redrew charts in {name}")
    print("charts already up to date" if not changed else f"{changed} screen(s) updated")


if __name__ == "__main__":
    main()
