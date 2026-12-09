"""Excel model for a deal's dashboard and its three fixed cases: three statements, price, DCF and LBO.

Every computed cell is an Excel formula, so the workbook recalculates when the client or the team change an input.

  Three statements  the forecast tab of the price workbook, row for row (same row numbers, so a figure is easy to
                    trace): income statement, balance sheet, cash flow and key ratios, the two actual years and
                    each forecast year
  Price             the tab Price & Scenarios: P/E, P/S and EV/EBITDA on the forward year, weighted, less write-downs
  DCF               the tab Cash flow value: free cash flow before interest, discounted, with the terminal value set
                    by an exit multiple or by growth in perpetuity, and two sensitivity tables
  LBO               what a buyer earns at the purchase price with the existing debt staying in the business: sources
                    and uses, debt paydown, exit, money multiple and return a year. Same method as the LBO tab of the
                    DCF and LBO model, on this case's forecast

The starting figures come from the `model` block of backend/app/deals/<deal>.json, which tools/deal_model.py reads
from the price workbook. Nothing here holds a deal's figures.

  build(inputs)     the reader's own case, as backend/live/dashboard_live.html sends it
  build_case(case)  a fixed case (base, bull or bear) as the workpaper sets it
"""
import io
from datetime import date

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.properties import PageSetupProperties

from . import catalog
from . import sources as SRC

FONT = "Arial"
BLUE = Font(name=FONT, color="1F4ED8")             # inputs
BOLD = Font(name=FONT, bold=True)
NORMAL = Font(name=FONT)
TITLE = Font(name=FONT, bold=True, size=13)
NOTE = Font(name=FONT, italic=True, color="475467", size=9)
HEAD = Font(name=FONT, bold=True, color="344054")
INPUT_FILL = PatternFill("solid", fgColor="FFFBEB")
BAND = PatternFill("solid", fgColor="EEF0F3")
MONEY, PCT, MULT = '#,##0;(#,##0);"-"', '0.0%', '0.00"x"'
EXIT, PERP = "Exit multiple", "Growth in perpetuity"  # the two ways to set the terminal value
ST = "'Three statements'!"

LEVERS = [  # key, label, kind. Percentages arrive as 0-100 from the page and are stored as fractions
    ("pe", "Forward P/E multiple", MULT), ("ps", "Forward P/S multiple", MULT),
    ("eve", "Forward EV/EBITDA multiple", MULT), ("pfcf", "P/FCF multiple (cross-check only)", MULT),
    ("wpe", "Weight on P/E", PCT), ("wps", "Weight on P/S", PCT), ("wev", "Weight on EV/EBITDA", PCT),
    ("wipwd", "Write-down of work in progress", PCT), ("invwd", "Write-down of inventory", PCT),
    ("fees", "Transaction fees and costs", MONEY), ("debt", "New acquisition borrowing", MONEY),
    ("client", "Client's indicative price", MONEY),
    ("dr", "Discount rate, cash flow value", PCT), ("xm", "Exit multiple on terminal-year EBITDA", MULT),
    ("lg", "Long-run growth, perpetuity method", PCT), ("ctax", "Cash tax rate on EBIT, cash flow value", PCT),
]
HELD = [  # settings the dashboard does not offer: held as the workpaper sets them, open to change in the workbook
    ("capex", "Capital expenditure as % of amortization", PCT), ("divpaid", "Dividends paid each forecast year", MONEY),
    ("other", "Other debt-like items deducted", MONEY),
]
MAX_YEARS = 10
WIDE = 1e6  # growth and margin in %: the page does not cap them, so the workbook holds what the screen used


def _num(d: dict, k: str, lo: float = -1e12, hi: float = 1e12) -> float:
    try:
        v = float(d.get(k, 0))
    except (TypeError, ValueError):
        v = 0.0
    if v != v:  # NaN
        v = 0.0
    return max(lo, min(hi, v))


def model(deal: str | None = None) -> dict:
    """The deal's model settings; ValueError if it has none."""
    m = SRC.deal(deal).get("model")
    if not m:
        raise ValueError("this deal has no model settings")
    return m


def _defaults(m: dict) -> dict:
    """Levers as the workpaper sets them (no write-down), as fractions and multiples."""
    s = m["settings"]
    lv = {k: float(s[k]["value"]) for k, _, _ in LEVERS + HELD if k in s}
    lv.update({"wipwd": 0.0, "invwd": 0.0})
    return lv


def _years(m: dict, n: int) -> list:
    first = int(m["forecast"][0][2:])
    return [f"FY{first + i}" for i in range(n)]


def build(inputs: dict, deal: str | None = None) -> bytes:
    """inputs: levers (percentages as 0-100), years: [{g, m}] from the first forecast year, year and tyear ('2029'),
    method ('exit' or 'perp'). Anything missing is held as the workpaper sets it: a lever at its setting, and a request
    with no years gets the workpaper's own forecast (the case it names, otherwise the base case), as on every other deal."""
    m = model(deal)
    years = inputs.get("years")
    years = [y if isinstance(y, dict) else {} for y in years] if isinstance(years, list) else []
    cases = m.get("cases") or {}
    held = None if years else (cases.get(str(inputs.get("case") or "")) or cases.get("base"))
    n = len(held["growth"]) if held else max(1, min(MAX_YEARS, len(years)))
    fy = _years(m, n)
    lv = _defaults(m)
    sent = inputs.get("levers")
    sent = dict(sent) if isinstance(sent, dict) else {}
    for new, old in (("wipwd", "wipconv"), ("invwd", "invuse")):  # a page loaded before 5 Dec 2026 sends the share kept, not the write-down
        if new not in sent and old in sent:
            sent[new] = 100 - _num(sent, old, 0, 100)
    for key, _, fmt in LEVERS:
        if key in sent:
            lv[key] = _num(sent, key) / (100 if fmt == PCT else 1)
    pick = lambda v, fallback: "FY" + str(v) if "FY" + str(v) in fy else fallback  # noqa: E731
    last = fy[min(2, n - 1)]  # the workpaper's own year (the third forecast year) where the forecast reaches it
    ty = str(inputs.get("tyear") or "")
    a = {"g": [float(x) for x in held["growth"]] if held else [_num(years[i], "g", -WIDE, WIDE) / 100 if i < len(years) else 0.0 for i in range(n)],
         "m": [float(x) for x in held["margin"]] if held else [_num(years[i], "m", -WIDE, WIDE) / 100 if i < len(years) else 0.0 for i in range(n)],
         "lv": lv, "year": pick(inputs.get("year"), last),
         "tyear": m["actual"][-1] if "FY" + ty == m["actual"][-1] else pick(ty, last),
         "method": PERP if inputs.get("method") == "perp" else EXIT, "case": None}
    return _book(m, a, deal)


def build_case(case: str, deal: str | None = None) -> bytes:
    """A fixed case as the workpaper sets it. KeyError if the deal has no such case."""
    m = model(deal)
    c = m["cases"][case]
    s = m["settings"]
    a = {"g": [float(x) for x in c["growth"]], "m": [float(x) for x in c["margin"]], "lv": _defaults(m),
         "year": s["year"]["value"], "tyear": s["tyear"]["value"], "method": EXIT, "case": case}
    return _book(m, a, deal)


def _book(m: dict, a: dict, deal: str | None) -> bytes:
    key = deal or catalog.DEFAULT_PROJECT
    name = catalog.PROJECTS.get(key, {}).get("name", key.title())
    cur = catalog.REGISTRY["projects"].get(key, {}).get("currency", "$")
    scope = f"{m.get('scope', 'combined')}, {cur}"
    n = len(a["g"])
    fy = _years(m, n)
    act0, act1 = m["actual"]
    close = m.get("close", act1)  # the closing balance sheet date in words, e.g. "31 Aug 2026"
    case = m["cases"][a["case"]] if a["case"] else None
    what = f"{case['name'].lower()} case model, as the workpaper sets it" if case else "your case from the adjustable dashboard"
    wb = Workbook()
    wb.calculation = CalcProperties(fullCalcOnLoad=True)  # openpyxl saves no results: have Excel work them out on opening
    first, lastc = "D", L(3 + n)  # forecast columns on Three statements (B and C are the two actual years)

    def put(ws, ref, value, font=NORMAL, fmt=None, fill=None):
        c = ws[ref]
        c.value, c.font = value, font
        if fmt:
            c.number_format = fmt
        if fill:
            c.fill = fill
        return c

    def note(ws, ref, text, last_col, chars):
        """A note that wraps across the sheet instead of running off to the right. chars: about how many fit on one line."""
        c = put(ws, ref, text, NOTE)
        ws.merge_cells(f"{ref}:{last_col}{c.row}")
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[c.row].height = 12.5 * max(1, -(-len(text) // chars))

    def right(ws, row, first_col, last_col):
        """Headings over figures sit on the right, like the figures."""
        for j in range(first_col, last_col + 1):
            ws.cell(row, j).alignment = Alignment(horizontal="right")

    def band(ws, row, text, width):
        for j in range(1, width + 1):
            ws.cell(row, j).fill = BAND
        put(ws, f"A{row}", text, HEAD)

    # ---------------------------------------------------------------- Inputs
    ws = wb.active
    ws.title = "Inputs"
    put(ws, "A1", f"{name}: {what} ({scope})", TITLE)
    note(ws, "A2", f"Built {date.today():%d %b %Y} by Diligence Workspace from {m['workbook']}. Blue cells on a yellow fill are inputs; "
                  "every other figure is a formula. Indicative only: the multiples are illustrative assumptions and the "
                  "starting figures are the seller's, not reconciled.", "C", 150)
    put(ws, "A3", "Sheets: Three statements, Price, DCF, LBO, Checks, Sources. Change an input here and every sheet follows.", NOTE)
    ref, r = {}, 5
    for j, h in enumerate(("Valuation levers", "Value", "As the workpaper sets it · cell"), 1):
        ws.cell(r, j, h).font = BOLD
    right(ws, r, 2, 2)
    r += 1
    s = m["settings"]

    def was(k, fmt):
        if k not in s:
            return "No write-down in the workpaper's price"
        v = s[k]["value"]
        shown = f"{v:.1%}" if fmt == PCT else (f"{v:.2f}x" if fmt == MULT else f"{v:,.0f}")
        return f"{shown} · {s[k]['cell']}"

    for k, label, fmt in LEVERS:
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", a["lv"][k], BLUE, fmt, INPUT_FILL)
        put(ws, f"C{r}", was(k, fmt), NOTE)
        ref[k] = f"Inputs!$B${r}"
        r += 1
    put(ws, f"A{r}", "Forward year for the multiples")
    c = put(ws, f"B{r}", a["year"], BLUE, None, INPUT_FILL)
    c.comment = Comment(f"{fy[0]} to {fy[-1]}. {act1} is the actual, so {fy[0]} is the next twelve months; the workpaper prices on "
                        f"{s['year']['value']}.", "Diligence Workspace")
    put(ws, f"C{r}", f"{s['year']['value']} · {s['year']['cell']}", NOTE)
    ref["year"] = f"Inputs!$B${r}"
    r += 1
    put(ws, f"A{r}", "Terminal year for the cash flow value")
    c = put(ws, f"B{r}", a["tyear"], BLUE, None, INPUT_FILL)
    c.comment = Comment(f"{act1} to {fy[-1]}. It is also the LBO's exit year. {act1} values the business at the exit multiple x {act1} "
                        "EBITDA, with no forecast, and gives the LBO no holding period.", "Diligence Workspace")
    put(ws, f"C{r}", f"{s['tyear']['value']} · {s['tyear']['cell']}", NOTE)
    ref["tyear"] = f"Inputs!$B${r}"
    r += 1
    put(ws, f"A{r}", "Terminal value method shown as the cash flow value")
    c = put(ws, f"B{r}", a["method"], BLUE, None, INPUT_FILL)
    c.comment = Comment(f"'{EXIT}' or '{PERP}'. Both are calculated on the DCF sheet; this picks the one shown as the result.", "Diligence Workspace")
    ref["method"] = f"Inputs!$B${r}"
    r += 2
    for j, h in enumerate(("Held as the workpaper sets them", "Value", "Cell"), 1):
        ws.cell(r, j, h).font = BOLD
    r += 1
    for k, label, fmt in HELD:
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", a["lv"][k], BLUE, fmt, INPUT_FILL)
        put(ws, f"C{r}", s[k]["cell"], NOTE)
        ref[k] = f"Inputs!$B${r}"
        r += 1
    r += 1
    for j, h in enumerate(("Forecast levers by year", "Revenue growth", "EBITDA margin"), 1):
        ws.cell(r, j, h).font = BOLD
    r += 1
    yrow = r
    for i in range(n):
        put(ws, f"A{r + i}", fy[i])
        put(ws, f"B{r + i}", a["g"][i], BLUE, PCT, INPUT_FILL)
        put(ws, f"C{r + i}", a["m"][i], BLUE, PCT, INPUT_FILL)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width = 50, 16, 62
    ws.freeze_panes = "A5"

    # ---------------------------------------------------------------- Three statements (rows as on the workpaper's forecast tab)
    st = wb.create_sheet("Three statements")
    put(st, "A1", f"{name}: three statements, {what} ({scope})", TITLE)
    st_note = (f"{act0} and {act1} are the figures the client provided, from {m['workbook']}, tab {m['sheet']} (cells in the last "
               f"column). {fy[0]} onward are estimates driven by the Inputs sheet. Row numbers match that tab. The cash flow statement is "
               "derived by the indirect method; the client provided none.")
    put(st, "A4", "Line", BOLD)
    for j, h in enumerate([act0, act1] + fy):
        put(st, f"{L(2 + j)}3", "Actual" if j < 2 else "Estimate", NOTE)
        put(st, f"{L(2 + j)}4", h, BOLD)
    right(st, 3, 2, 3 + n)
    right(st, 4, 2, 3 + n)
    src_col = L(4 + n)
    put(st, f"{src_col}4", "Workpaper cells", BOLD).alignment = Alignment(indent=1)
    width = 4 + n
    inc, bal = m["income"], m["balance"]

    def row(r, label, base=None, est=None, fmt=MONEY, bold=False, data=None, first_col="B"):
        """One line: `base` for the two actual years (a formula with {c} and {p}, or None), `est` for each forecast year;
        `data` is an input line from the workpaper (values and cells). {c} this column, {p} the one before."""
        f = BOLD if bold else NORMAL
        put(st, f"A{r}", label if data is None else data["label"], f)
        if data is not None:
            for j, v in enumerate(data["values"]):
                put(st, f"{L(2 + j)}{r}", v, f, fmt)
            put(st, f"{src_col}{r}", data["cells"], NOTE).alignment = Alignment(indent=1)
        elif base is not None:
            for j in range(0 if first_col == "B" else 1, 2):
                put(st, f"{L(2 + j)}{r}", "=" + base.format(c=L(2 + j), p=L(1 + j)), f, fmt)
        if est is not None:
            for i in range(n):
                put(st, f"{L(4 + i)}{r}", "=" + est.format(c=L(4 + i), p=L(3 + i), g=f"Inputs!$B${yrow + i}", m=f"Inputs!$C${yrow + i}"), f, fmt)

    band(st, 5, "ASSUMPTIONS (set on the Inputs sheet)", width)
    row(6, "Revenue growth", "IF({p}10=0,0,{c}10/{p}10-1)", "{g}", PCT, first_col="C")
    row(7, "EBITDA margin (all amortization added back)", "IF({c}10=0,0,{c}15/{c}10)", "{m}", PCT)
    band(st, 9, "INCOME STATEMENT", width)
    row(10, None, est="{p}10*(1+{c}6)", data=inc["rev"])
    row(11, None, est="IF({p}10=0,0,{c}10*{p}11/{p}10)", data=inc["dc"])
    row(12, "Gross profit", "{c}10-{c}11", "{c}10-{c}11")
    row(13, None, est="{c}12-({c}15-{c}14)", data=inc["opex"])
    row(14, None, est="{p}14", data=inc["amdc"])
    row(15, "EBITDA (all amortization added back)", "{c}12-{c}13+{c}14", "{c}10*{c}7", bold=True)
    row(16, "Amortization (operating expenses + direct costs)", "{c}21+{c}14", "{c}21+{c}14")
    row(17, None, est="{p}17", data=inc["int"])
    row(18, "Income before income taxes", "{c}15-{c}16-{c}17", "{c}15-{c}16-{c}17")
    row(19, None, est="IF($B$18<=0,0,MAX(0,{c}18)*$B$19/$B$18)", data=inc["tax"])
    row(20, "Net income", "{c}18-{c}19", "{c}18-{c}19", bold=True)
    row(21, None, est="IF($B$10=0,0,($B$14+$B$21)/$B$10*{c}10)", data=inc["amopex"])
    row(22, "Memo: EBITDA before the direct-cost add-back (earlier basis)", "{c}15-{c}14", "{c}15-{c}14")
    row(23, None, est=ref["divpaid"], data=inc["div"])
    band(st, 25, "BALANCE SHEET", width)
    row(26, None, est="MAX(0,{c}69)", data=bal["cash"])
    row(27, None, est="IF({p}10=0,0,{p}27/{p}10*{c}10)", data=bal["rec"])
    row(28, None, est="{p}28", data=bal["taxrec"])
    row(29, None, est="IF({p}10=0,0,{p}29/{p}10*{c}10)", data=bal["wip"])
    row(30, None, est="IF({p}10=0,0,{p}30/{p}10*{c}10)", data=bal["inv"])
    row(31, None, est="{p}31", data=bal["advrel"])
    row(32, None, est="{p}32", data=bal["advsh"])
    row(33, None, est="{p}33-{c}59-{c}52", data=bal["ppe"])
    row(34, "Total assets", "SUM({c}26:{c}33)", "SUM({c}26:{c}33)", bold=True)
    row(35, None, est="MAX(0,-{c}69)", data=bal["od"])
    row(36, None, est="{p}36", data=bal["loc"])
    row(37, None, est="IF({p}11=0,0,{p}37/{p}11*{c}11)", data=bal["ap"])
    row(38, None, est="{p}38", data=bal["taxpay"])
    row(39, None, est="{p}39", data=bal["duecc"])
    row(40, None, est="{p}40", data=bal["dueparent"])
    row(41, None, est="{p}41", data=bal["term"])
    row(42, "Total liabilities", "SUM({c}35:{c}41)", "SUM({c}35:{c}41)", bold=True)
    row(43, None, est="{p}43", data=bal["capital"])
    row(44, None, est="{p}44+{c}20-{c}23", data=bal["re"])
    row(45, "Total equity", "{c}43+{c}44", "{c}43+{c}44", bold=True)
    row(46, "Total liabilities and equity", "{c}42+{c}45", "{c}42+{c}45", bold=True)
    row(47, "Check: assets less liabilities and equity", "ROUND({c}34-{c}46,0)", "ROUND({c}34-{c}46,0)")
    band(st, 50, f"CASH FLOW STATEMENT (derived by the indirect method; {act0} needs the year before and is in the workpaper)", width)
    cf = dict(first_col="C")
    row(51, "Net income", "{c}20", "{c}20", **cf)
    row(52, "Amortization (operating expenses + direct costs)", "{c}16", "{c}16", **cf)
    row(53, "Change in receivables", "-({c}27-{p}27)", "-({c}27-{p}27)", **cf)
    row(54, "Change in work in progress", "-({c}29-{p}29)", "-({c}29-{p}29)", **cf)
    row(55, "Change in inventory", "-({c}30-{p}30)", "-({c}30-{p}30)", **cf)
    row(56, "Change in accounts payable", "{c}37-{p}37", "{c}37-{p}37", **cf)
    row(57, "Change in income taxes receivable and payable", "-({c}28-{p}28)+({c}38-{p}38)", "-({c}28-{p}28)+({c}38-{p}38)", **cf)
    row(58, "Cash from operations", "SUM({c}51:{c}57)", "SUM({c}51:{c}57)", bold=True, **cf)
    row(59, "Net capital expenditure", "-(({c}33-{p}33)+{c}52)", "-{c}52*" + ref["capex"], **cf)
    row(60, "Cash from investing", "{c}59", "{c}59", bold=True, **cf)
    row(61, "Change in line of credit", "{c}36-{p}36", "{c}36-{p}36", **cf)
    row(62, "Change in term debt", "{c}41-{p}41", "{c}41-{p}41", **cf)
    row(63, "Change in related-party and shareholder balances", "-({c}31-{p}31)-({c}32-{p}32)+({c}39-{p}39)+({c}40-{p}40)",
        "-({c}31-{p}31)-({c}32-{p}32)+({c}39-{p}39)+({c}40-{p}40)", **cf)
    row(64, "Dividends paid", "-{c}23", "-{c}23", **cf)
    row(65, "Change in share capital", "{c}43-{p}43", "{c}43-{p}43", **cf)
    row(66, "Cash from financing", "SUM({c}61:{c}65)", "SUM({c}61:{c}65)", bold=True, **cf)
    row(67, "Net change in cash", "{c}58+{c}60+{c}66+{c}72", "{c}58+{c}60+{c}66+{c}72", bold=True, **cf)
    row(68, "Opening cash, net of overdraft", "{p}26-{p}35", "{p}26-{p}35", **cf)
    row(69, "Closing cash, net of overdraft", "{c}68+{c}67", "{c}68+{c}67", bold=True, **cf)
    row(70, "Check: closing cash less balance sheet cash", "ROUND({c}69-({c}26-{c}35),0)", "ROUND({c}69-({c}26-{c}35),0)", **cf)
    row(71, "Free cash flow (operations + investing)", "{c}58+{c}60", "{c}58+{c}60", bold=True, **cf)
    row(72, "Opening equity difference, unexplained (in net change in cash)",
        "{c}44-({p}44+{c}20-{c}23)", "0", **cf)
    band(st, 73, "KEY RATIOS", width)
    row(74, "Gross margin", "IF({c}10=0,0,{c}12/{c}10)", "IF({c}10=0,0,{c}12/{c}10)", PCT)
    row(75, "Net margin", "IF({c}10=0,0,{c}20/{c}10)", "IF({c}10=0,0,{c}20/{c}10)", PCT)
    row(76, "EBITDA margin, earlier basis (before the direct-cost add-back)", "IF({c}10=0,0,{c}22/{c}10)", "IF({c}10=0,0,{c}22/{c}10)", PCT)
    row(77, "Interest-bearing debt, gross (overdraft + line of credit + term debt)", "{c}35+{c}36+{c}41", "{c}35+{c}36+{c}41")
    row(78, "Net debt (gross debt less cash)", "{c}77-{c}26", "{c}77-{c}26", bold=True)
    row(79, "Net debt / EBITDA", 'IF({c}15<=0,"n/m",{c}78/{c}15)', 'IF({c}15<=0,"n/m",{c}78/{c}15)', MULT)
    row(80, "Operating working capital (receivables + WIP + inventory - payables)", "{c}27+{c}29+{c}30-{c}37", "{c}27+{c}29+{c}30-{c}37")
    row(81, "Days to collect (receivables / revenue x 365)", "IF({c}10=0,0,{c}27/{c}10*365)", "IF({c}10=0,0,{c}27/{c}10*365)", "0")
    note(st, "A2", st_note, src_col, 150 + 16 * n)
    note(st, "A83", "How the forecast is built: revenue grows from the prior year; EBITDA = revenue x margin; direct costs keep their share of "
                   f"revenue and operating expenses are the balance; amortization is charged at its {act0} share of revenue; interest is held at "
                   f"{act1}; income tax is charged at the {act0} effective rate; receivables, work in progress and inventory move with revenue and "
                   "payables with direct costs; the line of credit and term debt are held and cash builds.", src_col, 150 + 16 * n)
    st.column_dimensions["A"].width = 64
    for j in range(2, 4 + n):
        st.column_dimensions[L(j)].width = 14
    st.column_dimensions[src_col].width = 18
    st.freeze_panes = "B5"
    nd = f"({ST}$C$78+{ref['other']})"  # net debt at the closing date and other debt-like items, deducted
    heads = f"{ST}$C$4:${lastc}$4"       # the last actual year and each forecast year

    # ---------------------------------------------------------------- Price
    pr = wb.create_sheet("Price")
    put(pr, "A1", "Price build (formulas)", TITLE)
    put(pr, "A2", "Forward year from Inputs; later forecast years show the earnings path but do not change the price.", NOTE)
    pick = lambda rr: f"INDEX({ST}$C${rr}:${lastc}${rr},MATCH({ref['year']},{heads},0))"  # noqa: E731
    rows = [
        ("Forward revenue", f"={pick(10)}"),
        ("Forward EBITDA", f"={pick(15)}"),
        ("Forward net income", f"={pick(20)}"),
        ("Forward free cash flow", f"={pick(71)}"),
        ("Equity value by P/E", f"={ref['pe']}*B6"),
        ("Equity value by P/S", f"={ref['ps']}*B4"),
        ("Equity value by EV/EBITDA, after net debt", f"={ref['eve']}*B5-{nd}"),
        ("Price before working-capital adjustment (weighted)", f"={ref['wpe']}*B8+{ref['wps']}*B9+{ref['wev']}*B10"),
        ("Less write-down of work in progress and inventory", f"=-({ref['wipwd']}*{ST}$C$29+{ref['invwd']}*{ST}$C$30)"),
        ("PRICE: equity value", "=B11+B12"),
        ("Implied enterprise value", f"=B13+{nd}"),
        ("Buyer equity required", f"=B13+{ref['fees']}-{ref['debt']}"),
        ("Our price less the client's price", f"=B13-{ref['client']}"),
        ("Check: weights add to 100%", f'=IF(ABS({ref["wpe"]}+{ref["wps"]}+{ref["wev"]}-1)<0.0001,"OK","FIX WEIGHTS")'),
        ("Cross-check: equity value by P/FCF", f"={ref['pfcf']}*B7"),
    ]
    for i, (label, f) in enumerate(rows):
        key_row = label.startswith(("PRICE", "Buyer"))
        put(pr, f"A{4 + i}", label, BOLD if key_row else NORMAL)
        put(pr, f"B{4 + i}", f, BOLD if key_row else NORMAL, MONEY)
    pr.column_dimensions["A"].width, pr.column_dimensions["B"].width = 52, 16

    # ---------------------------------------------------------------- DCF (the workpaper's Cash flow value tab)
    dc = wb.create_sheet("DCF")
    put(dc, "A1", "DCF: cash flow value (formulas)", TITLE)
    note(dc, "A2", f"Free cash flow before interest, discounted to {close}, plus a terminal value set in one of two ways: an exit multiple x "
                  "terminal-year EBITDA, or the terminal-year free cash flow growing for ever. A cross-check: the price does not use it.", L(max(2 + n, 7)), 150)
    put(dc, "A4", "Line", BOLD)
    dlast = L(2 + n)  # column B is the last actual year, C onward the forecast
    for j, h in enumerate([act1] + fy):
        put(dc, f"{L(2 + j)}4", h, BOLD)
    right(dc, 4, 2, 2 + n)
    names = {5: "Revenue", 6: "EBITDA (all amortization added back)", 7: "Amortization", 8: "EBIT (EBITDA less amortization)",
             9: "Cash tax on EBIT", 10: "Change in operating working capital", 11: "Net capital expenditure",
             12: "Unlevered free cash flow", 13: f"Years from {close}", 14: "Discount factor", 15: "Present value of free cash flow"}
    for rr, label in names.items():
        put(dc, f"A{rr}", label, BOLD if rr == 12 else NORMAL)
    for j in range(n + 1):
        c, s_col = L(2 + j), L(3 + j)  # this sheet's column and the same year on Three statements
        put(dc, f"{c}5", f"={ST}{s_col}10", fmt=MONEY)
        put(dc, f"{c}6", f"={ST}{s_col}15", fmt=MONEY)
        put(dc, f"{c}13", j, fmt="0")
        put(dc, f"{c}14", f"=1/(1+{ref['dr']})^{c}13", fmt="0.0000")
        if j:
            put(dc, f"{c}7", f"={ST}{s_col}16", fmt=MONEY)
            put(dc, f"{c}8", f"={c}6-{c}7", fmt=MONEY)
            put(dc, f"{c}9", f"=-MAX(0,{c}8)*{ref['ctax']}", fmt=MONEY)
            put(dc, f"{c}10", f"=SUM({ST}{s_col}53:{s_col}57)", fmt=MONEY)
            put(dc, f"{c}11", f"={ST}{s_col}59", fmt=MONEY)
            put(dc, f"{c}12", f"={c}6+{c}9+{c}10+{c}11", BOLD, MONEY)
            put(dc, f"{c}15", f"={c}12*{c}14", fmt=MONEY)
    span = lambda rr: f"$B${rr}:${dlast}${rr}"  # noqa: E731
    fspan = lambda rr: f"$C${rr}:${dlast}${rr}"  # noqa: E731
    dr, lg = ref["dr"], ref["lg"]
    crows = [
        (f"Terminal year, in years from {close}", f"=MATCH({ref['tyear']},{span(4)},0)-1", "0"),
        ("Present value of free cash flow to the terminal year", f"=SUMPRODUCT(({fspan(13)}<=B17)*{fspan(15)})", MONEY),
        ("Terminal-year EBITDA", f"=INDEX({span(6)},1,B17+1)", MONEY),
        ("Terminal-year unlevered free cash flow", f'=IF(B17=0,"n/a",INDEX({span(12)},1,B17+1))', MONEY),
        ("Discount factor at the terminal year", f"=1/(1+{dr})^B17", "0.0000"),
        ("Terminal value: exit multiple x terminal-year EBITDA", f"={ref['xm']}*B19", MONEY),
        ("Enterprise value, exit multiple method", "=B18+B22*B21", MONEY),
        ("Terminal value: free cash flow growing for ever", f'=IF(B17=0,"n/a",IF({dr}<={lg},"n/m",MAX(0,B20)*(1+{lg})/({dr}-{lg})))', MONEY),
        ("Enterprise value, perpetuity method", '=IF(ISNUMBER(B24),B18+B24*B21,"n/a")', MONEY),
        ("Less net debt and other debt-like items", f"=-{nd}", MONEY),
        ("Less write-down of work in progress and inventory", "=Price!B12", MONEY),
        ("EQUITY VALUE, exit multiple method", "=B23+B26+B27", MONEY),
        ("EQUITY VALUE, perpetuity method", '=IF(ISNUMBER(B25),B25+B26+B27,"n/a")', MONEY),
        ("CASH FLOW VALUE (method chosen on Inputs)", f'=IF({ref["method"]}="{PERP}",B29,B28)', MONEY),
        ("Growth for ever implied by the exit multiple", f'=IF(B17=0,"n/a",IF(B22+B20<=0,"n/m",(B22*{dr}-B20)/(B22+B20)))', PCT),
        ("Exit multiple implied by the perpetuity method", '=IF(ISNUMBER(B24),IF(B19<=0,"n/m",B24/B19),"n/a")', MULT),
        ("Cash flow value less the price by multiples", '=IF(ISNUMBER(B30),B30-Price!B13,"n/a")', MONEY),
    ]
    for i, (label, f, fmt) in enumerate(crows):
        key_row = label.startswith(("EQUITY", "CASH"))
        put(dc, f"A{17 + i}", label, BOLD if key_row else NORMAL)
        put(dc, f"B{17 + i}", f, BOLD if key_row else NORMAL, fmt)
    pv = lambda rate: f"SUMPRODUCT(({fspan(13)}<=$B$17)*{fspan(12)}/(1+{rate})^{fspan(13)})"  # noqa: E731
    put(dc, "A35", "Equity value, exit multiple method: discount rate (down) by exit multiple (across)", BOLD)
    put(dc, "A36", "Discount rate", NOTE)
    for j, step in enumerate((-1, -0.5, 0, 0.5, 1)):
        put(dc, f"{L(2 + j)}36", f"=MAX(0,{ref['xm']}+({step}))", BOLD, MULT)
    for i, step in enumerate((-0.05, 0, 0.05)):
        rr = 37 + i
        put(dc, f"A{rr}", f"=MAX(0.01,{dr}+({step}))", BOLD, PCT)
        for j in range(5):
            c = L(2 + j)
            put(dc, f"{c}{rr}", f"={pv(f'$A{rr}')}+{c}$36*$B$19/(1+$A{rr})^$B$17+$B$26+$B$27", fmt=MONEY)
    put(dc, "A41", "Equity value, perpetuity method: discount rate (down) by long-run growth (across)", BOLD)
    put(dc, "A42", "Discount rate", NOTE)
    for j, step in enumerate((-0.01, 0, 0.01)):
        put(dc, f"{L(2 + j)}42", f"={lg}+({step})", BOLD, PCT)
    for i, step in enumerate((-0.05, 0, 0.05)):
        rr = 43 + i
        put(dc, f"A{rr}", f"=MAX(0.01,{dr}+({step}))", BOLD, PCT)
        for j in range(3):
            c = L(2 + j)
            put(dc, f"{c}{rr}", f'=IF($B$17=0,"n/a",IF($A{rr}<={c}$42,"n/m",{pv(f"$A{rr}")}+MAX(0,$B$20)*(1+{c}$42)/($A{rr}-{c}$42)/(1+$A{rr})^$B$17+$B$26+$B$27))', fmt=MONEY)
    put(dc, "A47", "The middle cell of each table is the result above. The tables move with the inputs.", NOTE)
    dc.column_dimensions["A"].width = 54
    for j in range(2, max(3 + n, 8)):
        dc.column_dimensions[L(j)].width = 14

    # ---------------------------------------------------------------- LBO (method of the DCF and LBO model's LBO tab)
    lb = wb.create_sheet("LBO")
    put(lb, "A1", f"LBO: buyer returns at the purchase price (100% of the shares; closing on the {close} balance sheet)", TITLE)
    note(lb, "A2", "The buyer pays the price for the shares and takes on the existing debt. Each year, cash flow after tax, working capital, "
                  "capital spending and interest repays debt. At the exit year the business is valued at the exit multiple x that year's EBITDA, "
                  "and what is left after debt is the buyer's. Operating figures come from the Three statements sheet, so the LBO, the DCF and "
                  "the price share one forecast.", L(max(2 + n, 7)), 150)
    note(lb, "A3", "The LBO charges interest on the debt as it is repaid and cash tax at the DCF's rate. The three statements hold interest at "
                  f"{act1} and tax at the {act0} effective rate, as the price workbook does, so their cash balance is not the LBO's. "
                  + SRC.deal(deal).get("model_notes", {}).get("lbo", ""), L(max(2 + n, 7)), 150)
    for j, h in enumerate(("Deal inputs", "Value", "Where it comes from"), 1):
        lb.cell(5, j, h).font = BOLD
    avg = f"AVERAGE({ST}$B$77,{ST}$C$77)"
    deal_rows = [
        (6, "Purchase price for 100% of the shares", f"={ref['client']}", MONEY, "Inputs: client's indicative price"),
        (7, "Transaction fees and costs", f"={ref['fees']}", MONEY, "Inputs"),
        (8, "New acquisition borrowing", f"={ref['debt']}", MONEY, "Inputs"),
        (9, "Interest rate on the existing net debt", f"=IF({avg}<=0,0,{ST}$C$17/{avg})", '0.00%',
         f"{act1} interest and bank charges / average gross debt at the end of {act0} and {act1}"),
        (10, "Interest rate on new acquisition borrowing", "=B9", '0.00%', "Same rate until the client gives the financing terms. Type a rate to change it."),
        (11, "Cash tax rate", f"={ref['ctax']}", PCT, "Inputs: cash tax rate on EBIT"),
        (12, "Exit year", f"={ref['tyear']}", None, "Inputs: terminal year for the cash flow value"),
        (13, "Years held", f'=IFERROR(MATCH(B12,$B$27:${dlast}$27,0)-1,0)', "0", f"From {close} to the end of the exit year"),
        (14, "Exit multiple on exit-year EBITDA", f"={ref['xm']}", MULT, "Inputs: exit multiple on terminal-year EBITDA"),
    ]
    for rr, label, f, fmt, basis in deal_rows:
        put(lb, f"A{rr}", label)
        put(lb, f"B{rr}", f, BLUE if rr == 10 else NORMAL, fmt, INPUT_FILL if rr == 10 else None)
        put(lb, f"C{rr}", basis, NOTE)
    put(lb, "A16", "Sources and uses at closing", BOLD)
    su = [
        (17, "Purchase of the shares", "=B6", False), (18, "Transaction fees and costs", "=B7", False), (19, "Total uses", "=B17+B18", True),
        (20, "New acquisition borrowing", "=B8", False), (21, "Buyer equity invested", "=B19-B20", True), (22, "Total sources", "=B20+B21", True),
        (23, f"Memo: existing net debt taken on, {close}", f"={nd}", False),
        (24, "Memo: enterprise value paid (price + existing net debt)", "=B17+B23", False),
        (25, f"Memo: enterprise value paid / {act1} EBITDA", f'=IF({ST}$C$15<=0,"n/m",B24/{ST}$C$15)', False),
    ]
    for rr, label, f, bold in su:
        put(lb, f"A{rr}", label, BOLD if bold else NORMAL)
        put(lb, f"B{rr}", f, BOLD if bold else NORMAL, MULT if rr == 25 else MONEY)
    put(lb, "A27", "Debt paydown", BOLD)
    for j, h in enumerate([act1] + fy):
        put(lb, f"{L(2 + j)}27", h, BOLD)
    right(lb, 5, 2, 2)
    right(lb, 27, 2, 2 + n)
    pay = {28: "EBITDA", 29: "Operating profit (EBIT)", 30: "Less: increase in working capital", 31: "Less: capital spending",
           32: "Less: interest on the existing net debt", 33: "Less: interest on new acquisition borrowing",
           34: "Less: cash tax on profit after interest", 35: "Cash flow available to repay debt",
           36: "New acquisition borrowing, closing balance", 37: "Existing net debt, closing balance", 38: "Net debt, closing balance",
           39: "Net debt / EBITDA"}
    for rr, label in pay.items():
        put(lb, f"A{rr}", label, BOLD if rr in (35, 38) else NORMAL)
    put(lb, "B28", f"={ST}$C$15", fmt=MONEY)
    put(lb, "B36", "=B20", fmt=MONEY)
    put(lb, "B37", "=B23", fmt=MONEY)
    put(lb, "B38", "=B36+B37", BOLD, MONEY)
    for i in range(n):
        c, p, s_col = L(3 + i), L(2 + i), L(4 + i)
        put(lb, f"{c}28", f"={ST}{s_col}15", fmt=MONEY)
        put(lb, f"{c}29", f"={ST}{s_col}15-{ST}{s_col}16", fmt=MONEY)
        put(lb, f"{c}30", f"=SUM({ST}{s_col}53:{s_col}57)", fmt=MONEY)
        put(lb, f"{c}31", f"={ST}{s_col}59", fmt=MONEY)
        put(lb, f"{c}32", f"=-MAX(0,{p}37)*$B$9", fmt=MONEY)
        put(lb, f"{c}33", f"=-{p}36*$B$10", fmt=MONEY)
        put(lb, f"{c}34", f"=-MAX(0,{c}29+{c}32+{c}33)*$B$11", fmt=MONEY)
        put(lb, f"{c}35", f"={c}28+{c}30+{c}31+{c}32+{c}33+{c}34", BOLD, MONEY)
        put(lb, f"{c}36", f"=MAX(0,{p}36-MAX(0,{c}35))", fmt=MONEY)
        put(lb, f"{c}37", f"={p}37-({c}35-({p}36-{c}36))", fmt=MONEY)
        put(lb, f"{c}38", f"={c}36+{c}37", BOLD, MONEY)
        put(lb, f"{c}39", f'=IF({c}28<=0,"n/m",{c}38/{c}28)', fmt=MULT)
    put(lb, "A41", "Exit", BOLD)
    held = "OR(NOT(ISNUMBER(B45)),B46<=0)"
    ex = [
        (42, "Exit-year EBITDA", f'=IF(B13<1,"n/a",INDEX($B$28:${dlast}$28,1,B13+1))', MONEY, False),
        (43, "Enterprise value at exit", '=IF(ISNUMBER(B42),B14*B42,"n/a")', MONEY, False),
        (44, "Less: net debt at exit", f'=IF(ISNUMBER(B42),-INDEX($B$38:${dlast}$38,1,B13+1),"n/a")', MONEY, False),
        (45, "Equity value at exit", '=IF(ISNUMBER(B42),B43+B44,"n/a")', MONEY, True),
        (46, "Buyer equity invested", "=B21", MONEY, False),
        (47, "Money multiple (equity at exit / equity invested)", f'=IF({held},"n/m",MAX(0,B45)/B46)', MULT, True),
        (48, "Return a year (IRR)", f'=IF({held},"n/m",IF(B45<=0,-1,(B45/B46)^(1/B13)-1))', PCT, True),
    ]
    for rr, label, f, fmt, bold in ex:
        put(lb, f"A{rr}", label, BOLD if bold else NORMAL)
        put(lb, f"B{rr}", f, BOLD if bold else NORMAL, fmt)
    put(lb, "A50", "Return a year by purchase price (down) and exit multiple (across)", BOLD)
    put(lb, "A51", "Price for the shares", NOTE)
    put(lb, "B51", "Price", BOLD)
    for j, step in enumerate((-1, -0.5, 0, 0.5, 1)):
        put(lb, f"{L(3 + j)}51", f"=MAX(0,$B$14+({step}))", BOLD, MULT)
    prices = [("Our price (Price sheet)", "=Price!$B$13")] + [(f"{k:.0%} of the purchase price", f"=$B$6*{k}") for k in (0.7, 0.85, 1, 1.15, 1.3)]
    for i, (label, f) in enumerate(prices):
        rr = 52 + i
        put(lb, f"A{rr}", label)
        put(lb, f"B{rr}", f, BOLD, MONEY)
        for j in range(5):
            c = L(3 + j)
            eq, inv = f"({c}$51*$B$42+$B$44)", f"($B{rr}+$B$18-$B$20)"
            put(lb, f"{c}{rr}", f'=IF(OR(NOT(ISNUMBER($B$42)),{inv}<=0),"n/m",IF({eq}<=0,-1,({eq}/{inv})^(1/$B$13)-1))', fmt=PCT)
    right(lb, 51, 2, 2)
    put(lb, "A59", "Highest price for the shares that still earns a target return a year", BOLD)
    put(lb, "A60", "Target return a year", NOTE)
    put(lb, "B60", "Target", BOLD)
    right(lb, 60, 2, 2)
    for j in range(5):
        put(lb, f"{L(3 + j)}60", f"={L(3 + j)}51", BOLD, MULT)
    for i, step in enumerate((-0.05, 0, 0.05, 0.1)):
        rr = 61 + i
        put(lb, f"A{rr}", "The DCF's discount rate" if step == 0 else f"The DCF's discount rate {'+' if step > 0 else '−'} {abs(step) * 100:.0f} points")
        put(lb, f"B{rr}", f"=MAX(0.01,{dr}+({step}))", BOLD, PCT)
        for j in range(5):
            c = L(3 + j)
            put(lb, f"{c}{rr}", f'=IF(NOT(ISNUMBER($B$42)),"n/a",MAX(0,{c}$60*$B$42+$B$44)/(1+$B{rr})^$B$13-($B$18-$B$20))', fmt=MONEY)
    note(lb, "A66", "A return of -100% means the business is worth less than its debt at exit. Returns are before any dividends: cash flow repays "
                   "debt first and builds cash after.", L(max(2 + n, 7)), 150)
    lb.column_dimensions["A"].width = 54
    lb.column_dimensions["B"].width = 16
    for j in range(3, max(3 + n, 8)):
        lb.column_dimensions[L(j)].width = 14

    # ---------------------------------------------------------------- Checks
    ck = wb.create_sheet("Checks")
    put(ck, "A1", "Checks", TITLE)
    put(ck, "A2", "Each line is a formula. OK means the model agrees with itself and, for a fixed case, with the workpaper.", NOTE)
    for j, h in enumerate(("Check", "Result", "This model", "Workpaper", "Workpaper cell"), 1):
        ck.cell(4, j, h).font = BOLD
    right(ck, 4, 3, 4)
    checks = [
        ("Balance sheet balances in every year", f'=IF(SUMPRODUCT(ABS({ST}B47:{lastc}47))=0,"OK","CHECK")', None, None, None),
        ("Closing cash agrees with the balance sheet in every year", f'=IF(SUMPRODUCT(ABS({ST}C70:{lastc}70))=0,"OK","CHECK")', None, None, None),
        ("Method weights add to 100%", "=Price!B17", None, None, None),
        ("LBO: sources equal uses", '=IF(ABS(LBO!B22-LBO!B19)<0.5,"OK","CHECK")', None, None, None),
        ("LBO and DCF value the same exit-year EBITDA", '=IF(ISNUMBER(LBO!B42),IF(ABS(LBO!B42-DCF!B19)<0.5,"OK","CHECK"),"OK")', None, None, None),
    ]
    if case:
        k = case["check"]
        end = len(m["forecast"]) - 1
        same = lambda cell, v: f'=IF(ABS({cell}-({v}))<1,"OK","DIFFERS")'  # noqa: E731
        col_ = L(4 + end)
        checks += [
            ("Price equals the workpaper's", same("Price!B13", k["price"]), "=Price!B13", k["price"], k["price_cell"]),
            ("Cash flow value, exit multiple, equals the workpaper's", same("DCF!B28", k["dcf_exit"]), "=DCF!B28", k["dcf_exit"], k["dcf_exit_cell"]),
            ("Cash flow value, perpetuity, equals the workpaper's", same("DCF!B29", k["dcf_perp"]), "=DCF!B29", k["dcf_perp"], k["dcf_perp_cell"]),
        ]
        for line, rr, label in (("rev", 10, "revenue"), ("ebitda", 15, "EBITDA"), ("ni", 20, "net income"), ("fcf", 71, "free cash flow"),
                                ("cash", 69, "closing cash"), ("netdebt", 78, "net debt"), ("assets", 34, "total assets")):
            v = k["lines"][line][end]
            checks.append((f"{m['forecast'][end]} {label} equals the workpaper's", same(f"{ST}{col_}{rr}", v), f"={ST}{col_}{rr}", v, f"{k['tab']} · row {rr}"))
    for i, (label, f, mine, theirs, cell) in enumerate(checks):
        rr = 5 + i
        put(ck, f"A{rr}", label)
        put(ck, f"B{rr}", f, BOLD)
        if mine:
            put(ck, f"C{rr}", mine, fmt=MONEY)
            put(ck, f"D{rr}", theirs, fmt=MONEY)
            put(ck, f"E{rr}", cell, NOTE)
    rr = 6 + len(checks)
    if case:
        put(ck, f"A{rr}", "The comparisons with the workpaper hold at the inputs this file was built with. Change an input and they will say DIFFERS, "
                          "as they should.", NOTE)
    else:
        base = m["cases"].get("base", {}).get("check")
        if base:
            put(ck, f"A{rr}", f"These are your own inputs, so there is no workpaper figure to compare with. At the workpaper's inputs the base case "
                              f"gives {cur}{base['price']:,.0f} ({base['price_cell']}).", NOTE)
    for c, w in zip("ABCDE", (58, 12, 16, 16, 40)):
        ck.column_dimensions[c].width = w

    # ---------------------------------------------------------------- Sources
    so = wb.create_sheet("Sources")
    put(so, "A1", "Q&A: sources and rationale", TITLE)
    so.append([])
    so.append(["#", "Category", "Question", "Figure", "Sheet", "Cell", "Why this value", "Open the cell"])
    for c in so[3]:
        c.font = BOLD
    for qid, cat, q, fig, sheet, cell, why in SRC.qa(deal):
        so.append([qid, cat, q, fig, sheet, cell, why, SRC.link(sheet, cell, deal)])
    for line in so.iter_rows(min_row=4):
        for c in line:
            c.font = NORMAL
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for c, w in zip("ABCDEFGH", (7, 14, 40, 18, 24, 10, 70, 30)):
        so.column_dimensions[c].width = w
    so.cell(so.max_row + 2, 1, f"Workbook: {m['workbook']} (02_Data_and_Models). Team: Xavier Chen, Jared Mount, "
                               "Michael Kiernan, Ben Beauchamp, An Pham.").font = NOTE

    for sh in wb.worksheets:  # prints one page wide, on its side
        sh.page_setup.orientation = "landscape"
        sh.page_setup.fitToWidth, sh.page_setup.fitToHeight = 1, 0
        sh.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
