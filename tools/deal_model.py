#!/usr/bin/env python3
"""Write the `model` block of backend/app/deals/<deal>.json from the deal's price workbook.

    python tools/deal_model.py thermostat /path/to/MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC.xlsx

The Excel models the app builds (backend/app/export_xlsx.py: three statements, DCF and LBO, for the reader's own
inputs and for each fixed case) start from this block: the last two years of the income statement and balance sheet,
the three cases' growth and margin, the valuation settings, and the workpaper's own result for each case, which the
workbook's Checks sheet and a test compare with.

Every figure is read from a cell of the workbook, found by its row label, and the cell is kept beside it. Nothing is
typed by hand: file a new version of the workbook, download it as .xlsx and rerun this. The workbook itself stays on
the Drive and is never committed. Needs openpyxl (backend/requirements.txt).
"""
import json
import pathlib
import re
import sys

from openpyxl import load_workbook

ROOT = pathlib.Path(__file__).resolve().parents[1]
FORECAST = "FY27 FY29 Forecast {case}"  # one tab per case; the base tab holds the two actual years
PRICE, CASHFLOW = "Price & Scenarios", "Cash flow value"
CASES = ("base", "bull", "bear")  # the order of the columns on the Price & Scenarios tab

# key, row label on the forecast tab (the start of it is enough), exact match?
INCOME = [("rev", "Revenue", True), ("dc", "Direct costs", True), ("opex", "Operating expenses excl. interest", False),
          ("amdc", "Add back: amortization inside direct costs", False), ("int", "Interest and bank charges", False),
          ("tax", "Income taxes", True), ("amopex", "Memo: amortization in operating expenses", False),
          ("div", "Memo: dividends declared", False)]
BALANCE = [("cash", "Cash", True), ("rec", "Receivables", True), ("taxrec", "Income taxes receivable", True),
           ("wip", "Work in progress", True), ("inv", "Inventory", True), ("advrel", "Advances to related companies", True),
           ("advsh", "Advances to a shareholder", True), ("ppe", "Tangible capital assets, net", True),
           ("od", "Bank overdraft", True), ("loc", "Bank loan (line of credit)", True), ("ap", "Accounts payable", True),
           ("taxpay", "Income taxes payable", True), ("duecc", "Due to companies under common control", True),
           ("dueparent", "Due to the parent company", False), ("term", "Term debt", False),
           ("capital", "Share capital", True), ("re", "Retained earnings", True)]
# Results the models are checked against: key, label on the forecast tab, exact match?
RESULT_LINES = [("rev", "Revenue", True), ("ebitda", "EBITDA (all amortization added back)", True), ("ni", "Net income", True),
                ("fcf", "Free cash flow (operations + investing)", True), ("cash", "Closing cash, net of overdraft", True),
                ("netdebt", "Net debt (gross debt less cash)", True), ("assets", "Total assets", True)]
# key, label on the Price & Scenarios tab, kind: the settings every case shares (read from the Base column)
SETTINGS = [("pe", "Forward P/E multiple", "x"), ("ps", "Forward P/S multiple", "x"), ("eve", "Forward EV/EBITDA multiple", "x"),
            ("year", "Forward year the multiples apply to", "text"),
            ("wpe", "Weight on P/E method", "pct"), ("wps", "Weight on P/S method", "pct"), ("wev", "Weight on EV/EBITDA method", "pct"),
            ("other", "Other debt-like items deducted", "money"), ("capex", "Capital expenditure as % of amortization", "pct"),
            ("divpaid", "Dividends paid each forecast year", "money"), ("fees", "Transaction fees and costs", "money"),
            ("debt", "New acquisition borrowing", "money"), ("client", "Client's indicative price", "money")]
DCF = [("dr", "Discount rate", "pct"), ("xm", "Exit multiple on terminal-year EBITDA", "x"),
       ("lg", "Long-run growth, perpetuity method", "pct"), ("ctax", "Cash tax rate on EBIT", "pct"), ("tyear", "Terminal year", "text")]


def _rows(ws, first=1, last=None):
    for r in range(first, (last or ws.max_row) + 1):
        v = ws.cell(r, 1).value
        if isinstance(v, str) and v.strip():
            yield r, v.strip()


def _find(ws, label, exact, first=1, last=None, nth=1):
    for r, text in _rows(ws, first, last):
        if (text == label) if exact else text.startswith(label):
            nth -= 1
            if not nth:
                return r, text
    sys.exit(f"'{label}' not found on tab '{ws.title}' (rows {first} to {last or ws.max_row})")


def _col(ws, header_row, title):
    for c in range(2, ws.max_column + 1):
        v = ws.cell(header_row, c).value
        if isinstance(v, str) and v.strip().split(" (")[0] == title:
            return c
    sys.exit(f"no column '{title}' in row {header_row} of '{ws.title}'")


def _num(ws, r, c):
    v = ws.cell(r, c).value
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        sys.exit(f"'{ws.title}'!{ws.cell(r, c).coordinate} is not a number ({v!r}): open the workbook in Excel or Sheets, "
                 "let it calculate, and download it again")
    return v


def build(path: pathlib.Path) -> dict:
    wb = load_workbook(path, data_only=True)
    f = wb[FORECAST.format(case="base")]
    head, _ = _find(f, "Line", True)
    years = [f.cell(head, c).value for c in range(2, f.max_column + 1)]
    actual = [y for y in years if isinstance(y, str) and y.startswith("FY") and "(Est)" not in y][-2:]
    est = [y.split(" (")[0] for y in years if isinstance(y, str) and "(Est)" in y]
    c0, c1 = _col(f, head, actual[0]), _col(f, head, actual[1])
    inc0, _ = _find(f, "INCOME STATEMENT", True)
    bs0, _ = _find(f, "BALANCE SHEET", True)
    cf0, _ = _find(f, "CASH FLOW STATEMENT", False)
    letter = lambda c: f.cell(1, c).column_letter  # noqa: E731

    def lines(spec, first, last):
        out = {}
        for key, label, exact in spec:
            r, text = _find(f, label, exact, first, last)
            out[key] = {"label": text, "values": [_num(f, r, c0), _num(f, r, c1)], "cells": f"{letter(c0)}{r}:{letter(c1)}{r}"}
        return out

    p = wb[PRICE]
    ph, _ = _find(p, "Assumptions behind each price", True)
    cols = {case: _col(p, ph, case.title()) for case in CASES}
    cases = {}
    for case in CASES:
        g, m = [], []
        for y in est:
            rg, _ = _find(p, f"Revenue growth {y}", False, ph)
            rm, _ = _find(p, f"EBITDA margin {y}", False, ph)
            g.append(_num(p, rg, cols[case]))
            m.append(_num(p, rm, cols[case]))
        rp, _ = _find(p, "PRICE: equity value", True)
        cf = wb[CASHFLOW]
        k = CASES.index(case) + 1
        rx, _ = _find(cf, "EQUITY VALUE, EXIT MULTIPLE METHOD", True, nth=k)
        rq, _ = _find(cf, "EQUITY VALUE, PERPETUITY METHOD", True, nth=k)
        tab = wb[FORECAST.format(case=case)]
        th, _ = _find(tab, "Line", True)
        results = {}
        for key, label, exact in RESULT_LINES:
            r, _ = _find(tab, label, exact, th)
            results[key] = [round(_num(tab, r, _col(tab, th, y)), 2) for y in est]
        cases[case] = {"name": case.title(), "growth": g, "margin": m,
                       "check": {"price": round(_num(p, rp, cols[case]), 2), "price_cell": f"{PRICE} · {letter(cols[case])}{rp}",
                                 "dcf_exit": round(_num(cf, rx, 2), 2), "dcf_exit_cell": f"{CASHFLOW} · B{rx}",
                                 "dcf_perp": round(_num(cf, rq, 2), 2), "dcf_perp_cell": f"{CASHFLOW} · B{rq}",
                                 "lines": results, "tab": tab.title}}

    settings = {}
    for key, label, kind in SETTINGS:
        r, _ = _find(p, label, False, ph)
        v = p.cell(r, cols["base"]).value
        settings[key] = {"value": v if kind == "text" else _num(p, r, cols["base"]), "kind": kind, "cell": f"{PRICE} · {letter(cols['base'])}{r}"}
    cf = wb[CASHFLOW]
    for key, label, kind in DCF:
        r, _ = _find(cf, label, False, 1, 12)
        v = cf.cell(r, 2).value
        settings[key] = {"value": v if kind == "text" else _num(cf, r, 2), "kind": kind, "cell": f"{CASHFLOW} · B{r}"}
    # P/FCF is a cross-check only and has no cell of its own on the price tab: the dashboard starts it at the P/E multiple
    settings["pfcf"] = dict(settings["pe"])

    title = str(f.cell(1, 1).value or "")  # "...forecast, base case (DEF + UVW combined, C$)": what the figures cover
    scope = title[title.rfind("(") + 1: title.rfind(")")].rsplit(",", 1)[0].strip() if "(" in title else ""
    ry, text = _find(cf, "Years from ", False)  # "Years from August 31, 2026": the closing balance sheet the values are discounted to
    return {
        "_about": "Written by tools/deal_model.py from the price workbook; do not edit by hand. The figures the app's Excel "
                  "models start from, each with its cell.",
        "workbook": path.stem, "sheet": f.title, "scope": scope, "close": text[len("Years from "):], "actual": actual, "forecast": est,
        "income": lines(INCOME, inc0, bs0), "balance": lines(BALANCE, bs0, cf0),
        "settings": settings, "cases": cases,
    }


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    deal, path = sys.argv[1], pathlib.Path(sys.argv[2])
    target = ROOT / "backend" / "app" / "deals" / f"{deal}.json"
    d = json.loads(target.read_text(encoding="utf-8"))
    block = build(path)
    if d.get("workbook") and block["workbook"] != d["workbook"]:
        sys.exit(f"{target.name} cites {d['workbook']}; this file is {block['workbook']}. Update the deal's workbook name and tab ids first.")
    d["model"] = block
    text = json.dumps(d, indent=1, ensure_ascii=False)
    # keep each row of figures on one line: [9060135, 11743070.37] rather than one number a line
    text = re.sub(r"\[\n\s+([^\[\]{}]*?)\n\s+\]", lambda m: "[" + re.sub(r",\n\s+", ", ", m.group(1)) + "]", text)
    target.write_text(text + "\n", encoding="utf-8")
    c = block["cases"]
    print(f"wrote model for {deal} from {block['workbook']}: " + ", ".join(f"{k} {v['check']['price']:,.0f}" for k, v in c.items()))


if __name__ == "__main__":
    main()
