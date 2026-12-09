"""Excel model of the adjustable dashboard for any deal with settings (backend/app/deals/<deal>.json, `dashboard`).

Every computed cell is an Excel formula on the Inputs sheet, so the workbook recalculates when an input changes. Same steps
as backend/app/deal_engine.py; column C of the Price sheet holds what the dashboard showed, to check the formulas against.

  Three statements  the case's income statement, cash flow statement and balance sheet with the reader's changes, beside
                    the same lines as the workpaper gives them
  DCF               the discounted cash flow, year by year, with the terminal value both ways
  LBO               buyer returns as the workpaper works them out: equity in at closing, equity out at the exit multiple
  Forecast, Price   the lines the price uses, and each method weighted and less deductions

  build(deal, inputs)              the reader's own case
  build(deal, {"case": c}, True)   a fixed case as the workpaper sets it (KeyError if the deal has no such case)
"""
import io
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.properties import PageSetupProperties

from . import catalog, deal_engine, sources

FONT = "Arial"
BLUE, BOLD, NORMAL = Font(name=FONT, color="1F4ED8"), Font(name=FONT, bold=True), Font(name=FONT)
TITLE, NOTE = Font(name=FONT, bold=True, size=13), Font(name=FONT, italic=True, color="475467", size=9)
INPUT_FILL = PatternFill("solid", fgColor="FFFBEB")
MONEY, PCT, MULT = '#,##0;(#,##0);"-"', '0.00"%"', '0.00"x"'
RIGHT = Alignment(horizontal="right")


def _note(ws, ref, text, last_col, chars=150):
    """A note that wraps across the sheet instead of running off to the right. chars: about how many fit on one line."""
    c = ws[ref]
    c.value, c.font = text, NOTE
    ws.merge_cells(f"{ref}:{last_col}{c.row}")
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[c.row].height = 12.5 * max(1, -(-len(text) // chars))


def build(deal: str, raw: dict, fixed: bool = False) -> bytes:
    d = sources.deal(deal)
    cfg = d["dashboard"]
    if fixed:  # a fixed case: the workpaper's settings, nothing from the reader but which case
        case = raw["case"]
        cfg["cases"][case]  # KeyError for a case the deal does not have
        a = deal_engine.defaults(cfg)
        a["case"] = case
    else:
        a = deal_engine.clean(cfg, raw)
    res = deal_engine.price(cfg, a)
    years, n = cfg["years"], len(cfg["years"])
    wb = Workbook()

    # Inputs: one row per input, blue on yellow; every other sheet points here.
    ws = wb.active
    ws.title = "Inputs"
    case_name = cfg["cases"][a["case"]]["name"]
    name = catalog.PROJECTS.get(deal, {}).get("name") or cfg.get("name", deal.title())
    what = f"{case_name.lower()} case model, as the workpaper sets it" if fixed else "your case from the adjustable dashboard"
    ws["A1"], ws["A1"].font = f"{name}: {what} · {date.today().isoformat()}", TITLE
    _note(ws, "A2", f"Defaults from {cfg['workbook']}. Case: {case_name}. Blue cells are inputs; every other figure is a formula. "
                    "Sheets: Three statements, Forecast, Price, DCF, LBO, Checks, Sources.", "C", 110)
    ref, r = {}, 4

    def put(key, label, value, fmt):
        nonlocal r
        ws.cell(r, 1, label).font = NORMAL
        c = ws.cell(r, 2, value)
        c.font, c.fill, c.number_format = BLUE, INPUT_FILL, fmt
        ref[key] = f"Inputs!$B${r}"
        r += 1

    for m in cfg["methods"]:
        k = m["key"]
        if m["kind"] == "dcf":
            put(f"{k}_rate", f"{m['label']}: discount rate (%)", a[f"{k}_rate"], PCT)
            put(f"{k}_growth", f"{m['label']}: long-run growth (%)", a[f"{k}_growth"], PCT)
            put(f"{k}_exit", f"{m['label']}: exit multiple on {years[m['last']]} EBITDA", a[f"{k}_exit"], MULT)
            put(f"{k}_terminal", f"{m['label']}: terminal value by (growth or exit)", a[f"{k}_terminal"], "@")
        elif m["kind"] == "multiple":
            put(f"{k}_multiple", f"{m['label']} (x)", a[f"{k}_multiple"], MULT)
        else:
            put(f"{k}_units", f"Number of {m['unit_name']}", a[f"{k}_units"], "#,##0")
            put(f"{k}_per", f"Value per {m['unit_name'].rstrip('s')}", a[f"{k}_per"], MONEY)
        put(f"w_{k}", f"Weight on {m['label']} (%)", a[f"w_{k}"], PCT)
    for x in cfg["deductions"]:
        put(f"d_{x['key']}", f"Share of {x['label'][0].lower()}{x['label'][1:]} deducted (%)", a[f"d_{x['key']}"], PCT)
        put(f"amt_{x['key']}", f"{x['label']} (workpaper {x['ref']})", x["amount"], MONEY)
    for i, y in enumerate(years):
        put(f"adj{i}", f"{y} adjusted EBITDA, % above or below the case", a["adj"][i], PCT)
    put("tax", "Tax rate on the EBITDA change (%)", cfg.get("tax", 0), PCT)
    put("client", "Client's indicative price", a["client"], MONEY)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 62, 18

    # Forecast: the case's lines, then EBITDA and free cash flow after the reader's moves.
    fs = wb.create_sheet("Forecast")
    fs["A1"], fs["A1"].font = f"Forecast · {cfg['cases'][a['case']]['name']} case, as the workpaper gives it", TITLE
    for i, y in enumerate(years):
        fs.cell(3, i + 2, y).font = BOLD
    base, row = cfg["cases"][a["case"]]["lines"], 4
    at = {}
    for k, vals in base.items():
        fs.cell(row, 1, k).font = NORMAL
        for i, v in enumerate(vals):
            fs.cell(row, i + 2, v).number_format = MONEY
        at[k] = row
        row += 1
    row += 1
    for label, src, extra in (("Adjusted EBITDA, after your change", "Adjusted EBITDA", None),
                              ("Unlevered free cash flow, after your change", "Unlevered free cash flow", "Adjusted EBITDA")):
        if src not in at:
            continue
        fs.cell(row, 1, label).font = BOLD
        for i in range(n):
            c = col(i + 2)
            if extra is None:
                f = f"={c}{at[src]}*(1+{ref[f'adj{i}']}/100)"
            else:
                f = f"={c}{at[src]}+{c}{at[extra]}*{ref[f'adj{i}']}/100*(1-{ref['tax']}/100)"
            fs.cell(row, i + 2, f).number_format = MONEY
        at[src + "*"] = row
        row += 1
    row += 1
    eb = cfg.get("returns", {}).get("ebitda", "Adjusted EBITDA")
    for key, label, f in (("dE", f"Change in {eb[0].lower()}{eb[1:]} (your input)", "={c}{b}*{adj}/100"),
                          ("dN", "Change after tax", "={c}{dE}*(1-{tax}/100)"),
                          ("cum", "Change after tax, added up", "={p}{c}{dN}")):
        if eb not in at:
            break
        fs.cell(row, 1, label).font = NORMAL
        for i in range(n):
            c = col(i + 2)
            prev = f"{col(i + 1)}{row}+" if (key == "cum" and i) else ""
            fs.cell(row, i + 2, f.format(c=c, b=at[eb], adj=ref[f"adj{i}"], tax=ref["tax"], dE=at.get("dE"), dN=at.get("dN"), p=prev)).number_format = MONEY
        at[key] = row
        row += 1
    fs.column_dimensions["A"].width = 48
    for i in range(n):
        fs.column_dimensions[col(i + 2)].width = 14
        fs.cell(3, i + 2).alignment = RIGHT
    line = lambda k, i: f"Forecast!{col(i + 2)}{at.get(k + '*', at.get(k))}"

    # Price: each method, weighted, less deductions; column C is what the dashboard showed.
    ps = wb.create_sheet("Price")
    ps["A1"], ps["A1"].font = "How the price is built", TITLE
    ps["B3"], ps["C3"] = "Formula", "Dashboard showed"
    ps["B3"].font = ps["C3"].font = BOLD
    r, evs = 4, []
    for m, got in zip(cfg["methods"], res["methods"]):
        k = m["key"]
        if m["kind"] == "dcf":
            rate, g = ref[f"{k}_rate"], ref[f"{k}_growth"]
            idx = list(range(m["first"], m["last"] + 1))
            pv = "+".join(f"{line(m['fcf'], i)}/(1+{rate}/100)^{j + 1}" for j, i in enumerate(idx))
            last, t = line(m["fcf"], idx[-1]), len(idx)
            tv = (f'IF({ref[f"{k}_terminal"]}="exit",{line(m["ebitda"], m["last"])}*{ref[f"{k}_exit"]},'
                  f"{last}*(1+{g}/100)/({rate}/100-{g}/100))")
            f = f"={pv}+{tv}/(1+{rate}/100)^{t}"
        elif m["kind"] == "multiple":
            f = f"={line(m['line'], m['year'])}*{ref[f'{k}_multiple']}"
        else:
            f = f"={ref[f'{k}_units']}*{ref[f'{k}_per']}"
        ps.cell(r, 1, f"{m['label']} · enterprise value (workpaper {m['ref']})")
        ps.cell(r, 2, f).number_format = MONEY
        ps.cell(r, 3, round(got["ev"])).number_format = MONEY
        evs.append((f"B{r}", ref[f"w_{k}"]))
        r += 1
    ps.cell(r, 1, "Enterprise value, weighted").font = BOLD
    ps.cell(r, 2, "=(" + "+".join(f"{c}*{w}" for c, w in evs) + ")/(" + "+".join(w for _, w in evs) + ")").number_format = MONEY
    ps.cell(r, 3, round(res["ev"])).number_format = MONEY
    ev_row, r = r, r + 1
    ded = []
    for x, got in zip(cfg["deductions"], res["deductions"]):
        ps.cell(r, 1, f"Less {x['label'][0].lower()}{x['label'][1:]}")
        ps.cell(r, 2, f"={ref['amt_' + x['key']]}*{ref['d_' + x['key']]}/100").number_format = MONEY
        ps.cell(r, 3, round(got["value"])).number_format = MONEY
        ded.append(f"B{r}")
        r += 1
    ps.cell(r, 1, f"Price (equity value) · workpaper {cfg['price_ref']}").font = BOLD
    ps.cell(r, 2, f"=B{ev_row}-" + "-".join(ded)).number_format = MONEY
    ps.cell(r, 3, round(res["equity"])).number_format = MONEY
    ps.cell(r + 1, 1, "Against the client's price")
    ps.cell(r + 1, 2, f"=B{r}-{ref['client']}").number_format = MONEY
    ps.cell(r + 1, 3, round(res["gap"])).number_format = MONEY
    for c in ("B", "C"):
        ps[f"{c}{r}"].font = BOLD
    ps.column_dimensions["A"].width, ps.column_dimensions["B"].width, ps.column_dimensions["C"].width = 70, 18, 18

    price_row = r  # "Price (equity value)" on the Price sheet
    dcf_rows = {m["key"]: 4 + i for i, m in enumerate(cfg["methods"]) if m["kind"] == "dcf"}
    checks = [("Price by formula equals what the dashboard showed", f'=IF(ABS(Price!B{price_row}-Price!C{price_row})<1,"OK","DIFFERS")',
               f"=Price!B{price_row}", f"=Price!C{price_row}", "The dashboard's own arithmetic")]

    # Three statements: left, the case with the reader's changes (formulas); right, the same lines as the workpaper gives them.
    stm = cfg["cases"][a["case"]].get("statements")
    cash_at = {}
    if stm and "dE" in at:
        ts = wb.create_sheet("Three statements")
        ts["A1"], ts["A1"].font = f"{name}: three statements, {what}", TITLE
        ts_note = (f"Left: the {case_name.lower()} case with your changes to {eb[0].lower()}{eb[1:]} (formulas). Right: the same lines as the "
                   f"workpaper gives them ({cfg['workbook']}, tab {stm['tab']}). With no change the two sides are equal. A change in a "
                   f"year's EBITDA is taken as a change in operating expenses; tax follows at {cfg.get('tax', 0):g}% and the rest falls to "
                   "net income, cash and equity.")
        first = stm["balance"]["first"]
        w0 = n + 4  # the workpaper block starts one blank column after the model's
        for j, h in enumerate([first] + years):
            ts.cell(4, 2 + j, h).font = BOLD
            ts.cell(4, w0 + j, h).font = BOLD
        ts.cell(3, 2, "With your changes").font = NOTE
        ts.cell(3, w0, "As the workpaper gives it").font = NOTE
        ts.cell(4, 1, "Line").font = BOLD
        ts.cell(4, w0 + n + 1, "Workpaper row").font = BOLD
        r2, total = 5, {}

        def lines(title, rows, has_first):
            nonlocal r2
            ts.cell(r2, 1, title).font = BOLD
            r2 += 1
            for ln in rows:
                bold = ln["label"].startswith(("Total", "Gross", "Net income", "Adjusted EBITDA", "Cash from", "Closing"))
                ts.cell(r2, 1, ln["label"]).font = BOLD if bold else NORMAL
                vals = ln["values"] if has_first else [None] + ln["values"]
                for j, v in enumerate(vals):
                    if v is None:
                        continue
                    wp = ts.cell(r2, w0 + j, v)
                    wp.number_format, wp.font = MONEY, NOTE
                    here = f"{col(w0 + j)}{r2}"
                    i = j - 1  # the forecast year; -1 is the opening balance sheet, which no change reaches
                    kind = ln["moves"] if i >= 0 else ""
                    if kind == "ebitda":
                        f = f"={here}+Forecast!{col(i + 2)}{at['dE']}"
                    elif kind == "tax":
                        f = f"={here}-Forecast!{col(i + 2)}{at['dE']}*{ref['tax']}/100"
                    elif kind == "net":
                        f = f"={here}+Forecast!{col(i + 2)}{at['dN']}"
                    elif kind == "stock":
                        f = f"={here}+Forecast!{col(i + 2)}{at['cum']}"
                    elif kind == "stock_open" and i > 0:
                        f = f"={here}+Forecast!{col(i + 1)}{at['cum']}"
                    else:
                        f = f"={here}"
                    c = ts.cell(r2, 2 + j, f)
                    c.number_format, c.font = MONEY, (BOLD if bold else NORMAL)
                ts.cell(r2, w0 + n + 1, ln["cell"]).font = NOTE
                total[(title, ln["label"])] = r2
                r2 += 1
            r2 += 1

        lines("INCOME STATEMENT", stm["income"], False)
        lines("CASH FLOW STATEMENT", stm["cashflow"], False)
        lines(f"BALANCE SHEET (first column: {first}, as the seller reported it)", stm["balance"]["lines"], True)
        bs_title = f"BALANCE SHEET (first column: {first}, as the seller reported it)"
        ta, tl = total.get((bs_title, "Total assets")), total.get((bs_title, "Total liabilities and equity"))
        if ta and tl:
            ts.cell(r2 - 1, 1, "Check: assets less liabilities and equity").font = NORMAL
            for j in range(n + 1):
                ts.cell(r2 - 1, 2 + j, f"=ROUND({col(2 + j)}{ta}-{col(2 + j)}{tl},0)").number_format = MONEY
            checks.append(("Balance sheet balances in every year", f'=IF(SUMPRODUCT(ABS(\'Three statements\'!B{r2 - 1}:{col(n + 2)}{r2 - 1}))=0,"OK","CHECK")',
                           None, None, None))
        cash_row = total.get(("CASH FLOW STATEMENT", cfg.get("returns", {}).get("cash", "Closing cash")))
        if cash_row:
            cash_at = {i: f"'Three statements'!{col(3 + i)}{cash_row}" for i in range(n)}
        _note(ts, "A2", ts_note, col(w0 + n + 1), 230)
        for j in range(n + 1):
            for c0 in (2, w0):
                ts.cell(4, c0 + j).alignment = RIGHT
        ts.column_dimensions["A"].width = 40
        for j in range(2, w0 + n + 1):
            ts.column_dimensions[col(j)].width = 14
        ts.column_dimensions[col(n + 3)].width = 3
        ts.column_dimensions[col(w0 + n + 1)].width = 24
        ts.freeze_panes = "B5"

    # DCF: the discounted cash flow year by year (the Price sheet holds the same sum in one cell).
    for m in cfg["methods"]:
        if m["kind"] != "dcf":
            continue
        k = m["key"]
        ds = wb.create_sheet("DCF" if len(dcf_rows) == 1 else f"DCF {m['label']}"[:31])
        ds["A1"], ds["A1"].font = f"DCF: {m['label'][0].lower()}{m['label'][1:]}, year by year (formulas)", TITLE
        ds_note = (f"{years[m['first']]} to {years[m['last']]} free cash flow discounted 1, 2, 3... years, plus a terminal value on "
                   f"{years[m['last']]}: growth in perpetuity on its free cash flow, or an exit multiple of its EBITDA. Workpaper {m['ref']}.")
        idx = list(range(m["first"], m["last"] + 1))
        t = len(idx)
        ds.cell(4, 1, "Line").font = BOLD
        for j, i in enumerate(idx):
            ds.cell(4, 2 + j, years[i]).font = BOLD
        ds.cell(4, 2 + t, "Terminal").font = BOLD
        rate, g = ref[f"{k}_rate"], ref[f"{k}_growth"]
        for rr, label in ((5, f"{m['fcf']}, after your change"), (6, "Years"), (7, "Discount factor"), (8, "Present value")):
            ds.cell(rr, 1, label).font = BOLD if rr == 8 else NORMAL
        for j, i in enumerate(idx):
            c = col(2 + j)
            ds.cell(5, 2 + j, f"={line(m['fcf'], i)}").number_format = MONEY
            ds.cell(6, 2 + j, j + 1).number_format = "0"
            ds.cell(7, 2 + j, f"=1/(1+{rate}/100)^{c}6").number_format = "0.0000"
            ds.cell(8, 2 + j, f"={c}5*{c}7").number_format = MONEY
        lastc, tc = col(1 + t), col(2 + t)
        rows = [(10, "Terminal value: free cash flow growing for ever", f'=IF({rate}<={g},"n/m",{lastc}5*(1+{g}/100)/({rate}/100-{g}/100))', MONEY),
                (11, f"Terminal value: exit multiple x {years[m['last']]} EBITDA", f"={line(m['ebitda'], m['last'])}*{ref[f'{k}_exit']}", MONEY),
                (12, "Terminal value used (set on Inputs)", f'=IF({ref[f"{k}_terminal"]}="exit",B11,B10)', MONEY),
                (13, "Enterprise value (DCF)", f'=IF(ISNUMBER({tc}8),SUM(B8:{lastc}8)+{tc}8,"n/m")', MONEY),
                (14, "Terminal value share of the enterprise value", f'=IF(ISNUMBER(B13),IF(B13=0,0,{tc}8/B13),"n/m")', '0.0%')]
        ds.cell(5, 2 + t, "=B12").number_format = MONEY
        ds.cell(7, 2 + t, f"={lastc}7").number_format = "0.0000"
        ds.cell(8, 2 + t, f'=IF(ISNUMBER({tc}5),{tc}5*{tc}7,"n/m")').number_format = MONEY
        for rr, label, f, fmt in rows:
            ds.cell(rr, 1, label).font = BOLD if rr == 13 else NORMAL
            c = ds.cell(rr, 2, f)
            c.number_format, c.font = fmt, (BOLD if rr == 13 else NORMAL)
        _note(ds, "A2", ds_note, col(max(3 + t, 6)), 130)
        for j in range(t + 1):
            ds.cell(4, 2 + j).alignment = RIGHT
        ds.column_dimensions["A"].width = 52
        for j in range(2, 4 + t):
            ds.column_dimensions[col(j)].width = 15
        checks.append((f"{ds.title} sheet equals the Price sheet's line", f"=IFERROR(IF(ABS('{ds.title}'!B13-Price!B{dcf_rows[k]})<0.5,\"OK\",\"CHECK\"),\"CHECK\")",
                       f"='{ds.title}'!B13", f"=Price!B{dcf_rows[k]}", "Price sheet"))

    # LBO: buyer returns, as the workpaper's own table works them out.
    rt = cfg.get("returns")
    if rt and rt["ebitda"] in at and rt["debt"] in at and cash_at:
        lb = wb.create_sheet("LBO")
        x, ny = rt["exit_year"], rt["years"]
        lb["A1"], lb["A1"].font = f"LBO: buyer returns, {rt['hold']}", TITLE
        lb_note = ("The buyer pays the price for the shares and the catch-up items at closing, keeps the existing debt and sells at the exit "
                   f"multiple x {years[x]} EBITDA. Equity at exit is that value less debt plus cash. No new borrowing. The same "
                   "arithmetic as the workpaper's returns table; EBITDA and cash carry your changes.")
        lb.cell(4, 1, "Deal inputs").font = BOLD
        lb.cell(4, 2, "Value").font = BOLD
        rr = 5
        lb.cell(rr, 1, "Purchase price for the shares (Inputs: client's indicative price)")
        lb.cell(rr, 2, f"={ref['client']}").number_format = MONEY
        price_cell = f"$B${rr}"
        extras = []
        for e in rt["entry"]:
            rr += 1
            lb.cell(rr, 1, f"{e['label']}, paid at closing")
            c = lb.cell(rr, 2, e["amount"])
            c.number_format, c.font, c.fill = MONEY, BLUE, INPUT_FILL
            extras.append(f"$B${rr}")
        rr += 1
        lb.cell(rr, 1, "Buyer equity invested").font = BOLD
        c = lb.cell(rr, 2, "=" + "+".join([price_cell] + extras))
        c.number_format, c.font = MONEY, BOLD
        inv = f"$B${rr}"
        rr += 1
        lb.cell(rr, 1, f"Exit multiple on {years[x]} EBITDA")
        c = lb.cell(rr, 2, rt["exit"])
        c.number_format, c.font, c.fill = MULT, BLUE, INPUT_FILL
        mult = f"$B${rr}"
        rr += 1
        lb.cell(rr, 1, "Years held")
        c = lb.cell(rr, 2, ny)
        c.number_format, c.font, c.fill = "0", BLUE, INPUT_FILL
        held = f"$B${rr}"
        rr += 2
        lb.cell(rr, 1, "Exit").font = BOLD
        e0 = rr + 1
        ex = [(f"{years[x]} {rt['ebitda'][0].lower()}{rt['ebitda'][1:]}, after your change", f"={line(rt['ebitda'], x)}", MONEY, False),
              ("Enterprise value at exit", f"={mult}*B{e0}", MONEY, False),
              (f"Less: debt at the end of {years[x]}", f"=-{line(rt['debt'], x)}", MONEY, False),
              (f"Plus: cash at the end of {years[x]}", f"={cash_at[x]}", MONEY, False),
              ("Equity value at exit", f"=B{e0 + 1}+B{e0 + 2}+B{e0 + 3}", MONEY, True),
              ("Money multiple (equity at exit / equity invested)", f'=IF({inv}<=0,"n/m",MAX(0,B{e0 + 4})/{inv})', MULT, True),
              ("Return a year (IRR)", f'=IF(OR({inv}<=0,{held}<=0),"n/m",IF(B{e0 + 4}<=0,-1,(B{e0 + 4}/{inv})^(1/{held})-1))', '0.0%', True)]
        for i, (label, f, fmt, bold) in enumerate(ex):
            lb.cell(e0 + i, 1, label).font = BOLD if bold else NORMAL
            c = lb.cell(e0 + i, 2, f)
            c.number_format, c.font = fmt, (BOLD if bold else NORMAL)
        irr_cell = f"LBO!B{e0 + 6}"
        t0 = e0 + 9
        lb.cell(t0 - 1, 1, "Return a year by purchase price (down) and exit multiple (across)").font = BOLD
        lb.cell(t0, 1, "Price for the shares").font = NOTE
        lb.cell(t0, 2, "Price").font = BOLD
        for j, v in enumerate(rt["multiples"]):
            c = lb.cell(t0, 3 + j, v)
            c.number_format, c.font = MULT, BOLD
        ext = "+".join(extras) if extras else "0"
        prices = [("Our price (Price sheet)", f"=Price!$B${price_row}")] + [(f"{p:.0%} of the purchase price", f"={price_cell}*{p}") for p in (0.7, 0.85, 1, 1.15, 1.3)]
        for i, (label, f) in enumerate(prices):
            r3 = t0 + 1 + i
            lb.cell(r3, 1, label)
            c = lb.cell(r3, 2, f)
            c.number_format, c.font = MONEY, BOLD
            for j in range(len(rt["multiples"])):
                cc = col(3 + j)
                eq, put_in = f"({cc}${t0}*$B${e0}+$B${e0 + 2}+$B${e0 + 3})", f"($B{r3}+{ext})"
                lb.cell(r3, 3 + j, f'=IF(OR({put_in}<=0,{held}<=0),"n/m",IF({eq}<=0,-1,({eq}/{put_in})^(1/{held})-1))').number_format = '0.0%'
        _note(lb, "A2", lb_note, col(3 + len(rt["multiples"])), 150)
        lb.cell(4, 2).alignment = RIGHT
        lb.cell(t0, 2).alignment = RIGHT
        lb.column_dimensions["A"].width = 60
        lb.column_dimensions["B"].width = 16
        for j in range(3, 4 + len(rt["multiples"])):
            lb.column_dimensions[col(j)].width = 13
        if fixed and a["case"] in rt.get("check", {}):
            w = rt["check"][a["case"]]
            checks.append(("LBO return a year equals the workpaper's", f'=IF(ABS({irr_cell}-({w["irr"]}))<0.0005,"OK","DIFFERS")', f"={irr_cell}", w["irr"], w["cell"]))

    # Checks: each line a formula.
    if fixed:
        want = cfg["check"][a["case"]]
        checks.insert(1, ("Price equals the workpaper's (it prints whole dollars)", f'=IF(ABS(Price!B{price_row}-({want}))<=3,"OK","DIFFERS")',
                          f"=Price!B{price_row}", want, cfg["price_ref"]))
    ck = wb.create_sheet("Checks")
    ck["A1"], ck["A1"].font = "Checks", TITLE
    ck["A2"], ck["A2"].font = ("Each line is a formula. OK means the model agrees with itself" + (" and with the workpaper at the inputs this file was built with."
                               if fixed else " and with what the dashboard showed when this file was made.")), NOTE
    for j, h in enumerate(("Check", "Result", "This model", "Compared with", "Where"), 1):
        ck.cell(4, j, h).font = BOLD
    for i, (label, f, mine, theirs, where) in enumerate(checks):
        ck.cell(5 + i, 1, label)
        ck.cell(5 + i, 2, f).font = BOLD
        if mine is not None:
            pct_row = label.startswith("LBO return")
            ck.cell(5 + i, 3, mine).number_format = '0.0%' if pct_row else MONEY
            ck.cell(5 + i, 4, theirs).number_format = '0.0%' if pct_row else MONEY
            ck.cell(5 + i, 5, where).font = NOTE
    for c, w in zip("ABCDE", (58, 12, 16, 16, 40)):
        ck.column_dimensions[c].width = w

    # Sources: the deal's 'why this value' answers.
    so = wb.create_sheet("Sources")
    so.append(["ID", "Topic", "Question", "Figure", "Sheet", "Cell or place", "Why"])
    for c in so[1]:
        c.font = BOLD
    for qid, cat, q, fig, sheet, cell, why in sources.qa(deal):
        so.append([qid, cat, q, fig, sheet, cell, why])
    so.cell(so.max_row + 2, 1, f"Workbook: {cfg['workbook']} (02_Data_and_Models).").font = NOTE
    for i, w in enumerate((8, 16, 44, 16, 14, 16, 90), 1):
        so.column_dimensions[col(i)].width = w

    order = ["Inputs", "Three statements", "Forecast", "Price"]
    wb._sheets.sort(key=lambda sh: order.index(sh.title) if sh.title in order else len(order))  # the statements first; the rest as built
    wb.active = 0
    wb.calculation = CalcProperties(fullCalcOnLoad=True)  # openpyxl saves no results: have Excel work them out on opening
    ck.cell(4, 3).alignment = ck.cell(4, 4).alignment = RIGHT
    ps["B3"].alignment = ps["C3"].alignment = RIGHT
    for sh in wb.worksheets:  # one typeface throughout: a cell written without a font takes the workbook's
        for line_ in sh.iter_rows():
            for c in line_:
                if c.value is not None and c.font.name != FONT:
                    c.font = Font(name=FONT, bold=c.font.b, italic=c.font.i, color=c.font.color, size=c.font.sz)
    for sh in wb.worksheets:  # prints one page wide, on its side
        sh.page_setup.orientation = "landscape"
        sh.page_setup.fitToWidth, sh.page_setup.fitToHeight = 1, 0
        sh.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
