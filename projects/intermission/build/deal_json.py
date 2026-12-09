"""Write backend/app/deals/intermission.json: what the app needs to know about Project Intermission beyond its screens.

  qa         the 'why this value' answers (number look-up, export Sources sheet, dashboard table), from pages.qa
  dashboard  the settings the adjustable dashboard and its Excel model run on (backend/app/deal_engine.py,
             backend/app/export_deal.py and backend/live/deal_dashboard_live.html): forecast lines and the three statements
             per case, valuation methods, deductions, buyer returns, client's offer, and the workpaper's own answer for
             each case, which a test checks the engine reproduces.

Every figure comes from the model (model.py, v01.py) and cites its cell in the v02 price workbook.
"""
import json
import re

import model as m
import pages
from workbook import NAME, REF

LINES = ["Total revenue", "Adjusted EBITDA", "Net income", "Unlevered free cash flow", "Debt at year end"]

# The three statements, for the Excel model (backend/app/export_deal.py). Lines are in the workbook's order and carry
# the workbook's signs (costs are negatives, as on its Statements tabs). `moves` says how a line follows the dashboard's
# lever, a change in a year's adjusted EBITDA:
#   ebitda      by the change (taken as a change in operating expenses)
#   tax         by the change x the tax rate, the other way
#   net         by the change after tax
#   stock       by the changes after tax added up to that year (cash and equity build)
#   stock_open  the same, to the year before
INCOME = ["Total revenue", "Film rental", "Concession cost", "Gross profit", "Operating expenses (normalized)", "Adjusted EBITDA",
          "Depreciation and amortization", "Operating income (EBIT)", "Interest", "Income before tax", "Tax at 27%", "Net income"]
COSTS = ("Film rental", "Concession cost", "Operating expenses (normalized)", "Depreciation and amortization", "Interest", "Tax at 27%")
CASHFLOW = ["Net income", "Depreciation and amortization", "Change in working capital", "Cash from operations", "Capex", "Debt repaid",
            "Net change in cash", "Opening cash", "Closing cash", "Free cash flow to equity", "Unlevered free cash flow"]
MOVES = {"Operating expenses (normalized)": "ebitda", "Adjusted EBITDA": "ebitda", "Operating income (EBIT)": "ebitda", "Income before tax": "ebitda",
         "Tax at 27%": "tax", "Net income": "net", "Cash from operations": "net", "Net change in cash": "net", "Free cash flow to equity": "net",
         "Unlevered free cash flow": "net", "Opening cash": "stock_open", "Closing cash": "stock",
         "Cash": "stock", "Total assets": "stock", "Owners' equity": "stock", "Total liabilities and equity": "stock"}


def _statements(M, c):
    """One case's income statement, cash flow statement and balance sheet, each line with its row in the workbook."""
    C = M["cases"][c]
    inc, cf, bs = C["inc"], C["cf"], C["bs"]
    line = lambda k, vals, key: {"label": k, "values": [round(v, 2) for v in vals], "moves": MOVES.get(k, ""), "cell": REF[key]}  # noqa: E731
    b0 = dict(m.BS2025)  # Dec 31, 2025: the totals are sums of the seller's lines, as the workbook shows them
    b0["Total assets"] = sum(b0[k] for k in ("Cash", "Receivables", "Inventory", "Prepaid expenses", "Property and equipment, net"))
    b0["Total liabilities"] = sum(b0[k] for k in ("Film rent and trade payables", "Accrued expenses", "Gift cards and memberships", "Debt"))
    b0["Total liabilities and equity"] = b0["Total liabilities"] + b0["Owners' equity"]
    return {"tab": REF[f"is-{c}-Total revenue"].split(" › ")[0],
            "income": [line(k, [(-v if k in COSTS else v) for v in inc[k]], f"is-{c}-{k}") for k in INCOME],
            "cashflow": [line(k, cf[k], f"cf-{c}-{k}") for k in CASHFLOW],
            "balance": {"first": "FY2025", "lines": [line(k, [b0[k]] + bs[k], f"bs-{c}-{k}") for k in bs]}}


def _returns(M):
    """Buyer returns as the workbook's Returns tab works them out: what the Excel model's LBO sheet repeats."""
    rows = dict(M["returns"]["offer"]["rows"])
    cells = rows[m.MULTIPLE]
    sheet, first = REF[f"ret-offer-{m.MULTIPLE}"].split(" › ")  # the row at the default exit multiple; its return a year is in H, I, J
    irr_cell = lambda j: f"{sheet} › {'HIJ'[j]}{first[1:]}"  # noqa: E731
    return {"hold": "Dec 31, 2025 to Dec 31, 2029", "years": m.HOLD_YEARS, "exit_year": len(m.YEARS) - 1,
            "ebitda": "Adjusted EBITDA", "debt": "Debt at year end", "cash": "Closing cash",
            "entry": [{"label": f"Projector catch-up (all {m.PROJECTORS} projectors)", "amount": m.CATCHUP},
                      {"label": "Film rent payable catch-up", "amount": m.WC_ADJ}],
            "multiples": m.EXIT_MULTIPLES, "exit": m.MULTIPLE,
            "check": {c: {"irr": round(cells[c][2], 6), "equity": round(cells[c][0], 2), "cell": irr_cell(j)}
                      for j, c in enumerate(m.CASES)}}


def _cell(src):
    """'Sheet › B12' -> ('Sheet', 'B12'); any other place -> ('', place)."""
    hit = re.match(r"^(.*) › ([A-Z]+\d+(?::[A-Z]+\d+)?)$", src)
    return (hit.group(1), hit.group(2)) if hit else ("", src)


def build(M):
    C = M["cases"]
    qa = []
    for qid, cat, q, fig, src, why in pages.qa(M):
        sheet, cell = _cell(src)
        qa.append({"id": qid, "category": cat, "question": q, "figure": fig, "sheet": sheet, "cell": cell, "why": why})
    dash = {
        "currency": "$",
        "workbook": NAME,
        "years": m.YEARS,
        "cases": {c: {"name": m.CASE_NAME[c], "lines": {k: [round(v, 2) for v in m.FORECAST[c][k]] for k in LINES},
                      "statements": _statements(M, c)} for c in m.CASES},
        "returns": _returns(M),
        "methods": [
            {"key": "dcf", "kind": "dcf", "label": "Discounted cash flow", "fcf": "Unlevered free cash flow", "first": 1, "last": 3,
             "ebitda": "Adjusted EBITDA", "rate": round(m.RATE * 100, 4), "growth": round(m.GROWTH * 100, 4), "exit": m.MULTIPLE, "terminal": "growth",
             "weight": 100 / 3, "ref": REF["v-DCF enterprise value@1"]},
            {"key": "eve", "kind": "multiple", "label": "EV / FY2026E adjusted EBITDA", "line": "Adjusted EBITDA", "year": 0,
             "multiple": m.MULTIPLE, "weight": 100 / 3, "ref": REF["v-EV / EBITDA enterprise value@1"]},
            {"key": "unit", "kind": "per_unit", "label": "Price per screen", "units": m.SCREENS, "unit_name": "screens",
             "per": m.PER_SCREEN, "weight": 100 / 3, "ref": REF["v-Per-screen enterprise value@1"]},
        ],
        "deductions": [
            {"key": "nd", "label": "Net debt (debt less cash, Dec 31, 2025)", "amount": m.NET_DEBT, "share": 100, "ref": REF["v-Net debt@1"]},
            {"key": "catchup", "label": f"Projector catch-up ({m.PROJECTORS} projectors)", "amount": m.CATCHUP, "share": round(m.CATCHUP_SHARE * 100, 4),
             "ref": REF["v-Catch-up capex deducted@1"]},
            {"key": "wc", "label": "Rise in film rent payable", "amount": m.WC_ADJ, "share": 100, "ref": REF["v-Working-capital adjustment@1"]},
        ],
        "tax": round(m.TAX * 100, 4),
        "client": m.OFFER,
        "check": {c: round(C[c]["equity"]) for c in m.CASES},
        "price_ref": REF["v-Equity value (price)@1"],
    }
    return {"_about": "Written by projects/intermission/build/make.py; do not edit by hand. " + (__doc__ or "").split("\n")[0],
            "workbook": NAME, "sheet_url": "", "gid": {}, "qa": qa, "dashboard": dash}


def write(M, path):
    path.write_text(json.dumps(build(M), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
