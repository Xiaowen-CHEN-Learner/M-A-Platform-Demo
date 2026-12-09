"""Project Intermission's seller data pack and comparables sheet, the two workpapers the Financials, Model and Comparables
buttons open, as Project Thermostat's do. Values only, from the same facts the screens print (v01 seller package, the
model's balance sheet and debt schedule, the research lists in pages2.py).

    MNA_Data_ProjectIntermissionFinancials_draft_v01.xlsx    seller data pack
    MNA_Data_ProjectIntermissionComparables_draft_v01.xlsx   peers, public circuit and yardsticks
"""
import html
import re

from openpyxl import Workbook

import model as m
import pages2
import v01
from workbook import Sheet, MONEY, PCT, CENTS

DATAPACK = "MNA_Data_ProjectIntermissionFinancials_draft_v01"
COMPS = "MNA_Data_ProjectIntermissionComparables_draft_v01"
FICTION = "Fictional scenario for coursework. ABC Cinemas, XYZ Realty, Buyer Co. and the peers are invented. Market data is real and cited."


def plain(t):
    """Screen markup to sheet text: tags dropped, source tags kept as words."""
    return html.unescape(re.sub(r"<[^>]+>", " ", str(t))).replace("  ", " ").strip()


def _book(sheets):
    wb = Workbook()
    wb.remove(wb.active)
    return wb, {name: Sheet(wb.create_sheet(name)) for name in sheets}


def write_datapack(path):
    wb, S = _book(["Read me", "Income statements", "Drivers", "QoE bridge", "Balance sheet", "Debt", "Cost base", "Seller facts"])
    r = S["Read me"].title(DATAPACK)
    for k, v in [("What", "Seller data pack for ABC Cinemas: FY2022 to FY2025 as the seller reported it, the Dec 31, 2025 balance sheet and debt, "
                          "and the adjustments to EBITDA. Values only."),
                 ("Status", "management_provided_unreconciled: not tied to tax returns, bank statements or the ledger."),
                 ("Price model", "MNA_Data_ProjectIntermission_PriceScenarios_v02 uses these figures."),
                 ("Scenario", FICTION)]:
        r.text(k, v)
    r.widths(first=18, rest=110, n=1)

    H = v01.HISTORY
    s = S["Income statements"].title("Income statements as reported, FY2022 to FY2025 · $").head("Line", *m.HIST)
    for k in ("Admissions revenue", "Concession revenue", "Other revenue", "Total revenue", "Film rental", "Concession cost",
              "Gross profit", "Operating expenses", "Reported EBITDA"):
        s.row(k, H[k], bold=k in ("Total revenue", "Gross profit", "Reported EBITDA"))
    s.widths(first=40)

    d = S["Drivers"].title("Attendance and spend per patron, FY2022 to FY2025").head("Driver", *m.HIST)
    d.row("Attendance", H["Attendance"])
    d.row("Average ticket, $", [a / b for a, b in zip(H["Admissions revenue"], H["Attendance"])], fmt=CENTS)
    d.row("Concession spend per patron, $", [a / b for a, b in zip(H["Concession revenue"], H["Attendance"])], fmt=CENTS)
    d.row("Film rental, % of admissions", [a / b for a, b in zip(H["Film rental"], H["Admissions revenue"])], fmt=PCT)
    d.row("Concession cost, % of concession sales", [a / b for a, b in zip(H["Concession cost"], H["Concession revenue"])], fmt=PCT)
    d.widths(first=44)

    q = S["QoE bridge"].title("Reported to adjusted EBITDA, FY2022 to FY2025 · $").head("Line", *m.HIST)
    for k in ("Reported EBITDA", "Related-party rent to market", "Owner pay above market (added back)", "Insurance proceeds (one-time)", "Adjusted EBITDA"):
        q.row(k, H[k], bold=k.endswith("EBITDA"))
    q.row("Adjusted EBITDA margin", [a / b for a, b in zip(H["Adjusted EBITDA"], H["Total revenue"])], fmt=PCT)
    q.widths(first=44)

    b = S["Balance sheet"].title("Balance sheet at Dec 31, 2025 · $").head("Line", "Dec 31, 2025")
    for k, v in m.BS2025.items():
        b.row(k, [v])
    assets = sum(m.BS2025[k] for k in ("Cash", "Receivables", "Inventory", "Prepaid expenses", "Property and equipment, net"))
    b.row("Total assets", [assets], bold=True)
    b.row("Net debt (debt less cash)", [m.NET_DEBT], bold=True)
    b.widths(first=40)

    t = S["Debt"].title("Debt at Dec 31, 2025").head("Loan", "Balance, $", "Rate", "Repaid a year, $")
    for name, bal, rate, rep in m.DEBT:
        t.row(name, [bal, rate, rep], fmt=MONEY)
        t.ws.cell(t.r, 3).number_format = "0.00%"
    t.row("Gross debt", [sum(x[1] for x in m.DEBT), None, sum(x[3] for x in m.DEBT)], bold=True)
    t.widths(first=34)

    c = S["Cost base"].title("FY2025 operating expenses, normalized · $").head("Line", "FY2025", "Note")
    for name, v, note in m.COST_BASE:
        c.row(name, [v], note=note or None)
    c.row("Operating expenses, normalized", [sum(x[1] for x in m.COST_BASE)], bold=True)
    c.widths(first=34, rest=16, n=2)

    f = S["Seller facts"].title("Seller facts and their evidence status").head("ID", "Claim", "Entity", "Status", "Review")
    for fid, claim, ent, st, rev in [x for x in pages2.FACTS if x[0].startswith("F-01")]:
        f.r += 1
        for i, v in enumerate((fid, claim, ent, st, rev)):
            f.ws.cell(f.r, i + 1, v)
    f.widths(first=10, rest=60, n=4)
    wb.save(path)


def write_comparables(path):
    wb, S = _book(["Read me", "Peers", "Public circuit", "Yardsticks"])
    r = S["Read me"].title(COMPS)
    for k, v in [("What", "Nine fictional cinema peers near ABC's sites, Public Circuit A's U.S. segment as a yardstick, and published price ranges for small theaters."),
                 ("Status", "Peers: fictional_scenario. Public Circuit A: verified_public_record (S4). Ranges: broker and adviser rules of thumb (S18, S19, S5)."),
                 ("Price model", "MNA_Data_ProjectIntermission_PriceScenarios_v02 takes the multiple and the price per screen from the Yardsticks sheet's ranges."),
                 ("Scenario", FICTION)]:
        r.text(k, v)
    r.widths(first=18, rest=110, n=1)

    p = S["Peers"].title("Closest peers, nine fictional").head("ID", "Peer", "Region", "Screens", "Format")
    for row in pages2.PEERS:
        p.r += 1
        for i, v in enumerate(row):
            p.ws.cell(p.r, i + 1, v)
    p.r += 1
    p.ws.cell(p.r, 1, "Total screens")
    p.ws.cell(p.r, 4, sum(x[3] for x in pages2.PEERS))
    p.widths(first=10, rest=26, n=4)

    c = S["Public circuit"].title("Public Circuit A, U.S. segment FY2025, against ABC FY2025").head("Measure", "Public Circuit A", "ABC", "Reading")
    for row in pages2.CIRCUIT:
        c.r += 1
        for i, v in enumerate(row):
            c.ws.cell(c.r, i + 1, plain(v))
    c.widths(first=40, rest=40, n=3)

    y = S["Yardsticks"].title("What private sales have traded at").head("Yardstick", "Range", "How the model uses it")
    for row in pages2.YARDSTICKS:
        y.r += 1
        for i, v in enumerate(row):
            y.ws.cell(y.r, i + 1, plain(v))
    y.widths(first=48, rest=44, n=2)
    wb.save(path)
