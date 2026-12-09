"""The five Project Intermission money pages in Project Thermostat's layout: Deal overview, Financials, Valuation and
model, Three scenarios, Adjustable dashboard. Every figure comes from model.build() (v01 figures plus what v02 derives)."""
import model as m
import v01
from ui import (banner, body, callout, case_block, chart_stub, esc, exception, gate, h3, header, kpi, kpi_grid, lab,
                lead, legend, money, mult, note, pct, refs, row_of, section, table, text_table, usd, chip, pill, MONO, Text, Cell, cp, fixed)
from workbook import NAME, REF

CRUMB = "Client: Buyer Co. / Deals / Project Intermission"
PILLS = ["Coursework · pre-G1", "Cinemas · Northern NJ, Westchester, Central NJ", "Fictional scenario"]
WP = f"Workpaper {NAME}"
H = v01.HISTORY
F = m.FORECAST
ORDER = ("base", "bull", "bear")  # Thermostat shows base, bull, bear

# Open quality-of-earnings items: id, item, priority, what we asked for, effect on the price.
QOE = [
    ("Q-01", "Attendance grew 4.9% while the market is still below 2019", "HIGH", "R-01 admissions by title, week and site",
     "The base case grows attendance 4.5% in FY2026E. At 1.0% a year from FY2027E instead of the base path the price is $130,012 lower; at 0%, $368,501 lower."),
    ("Q-02", "Site 1 is rented from XYZ Realty, a related party, at $380,000 against $560,000 at market", "HIGH", "R-02 lease, side letters, rent opinion",
     "Already priced: $180,000 a year comes off adjusted EBITDA. A new lease at market is assumed from closing."),
    ("Q-03", "Film rent payable rose from $290,000 to $410,000", "HIGH", "R-03 aging by distributor",
     "$120,000 deducted from the price as debt-like until the aging shows normal terms."),
    ("Q-04", "11 of 18 screens run lamp projectors near end of life", "HIGH", "R-04 projector list, service records, quotes",
     "$990,000 to replace. Half, $495,000, is deducted; each further quarter is $247,500."),
    ("Q-05", "FY2025 other revenue includes a $120,000 insurance receipt", "MEDIUM", "R-05 insurance claim file",
     "Removed from adjusted EBITDA; no cash adjustment."),
    ("Q-06", "Owner pay is about $90,000 above a hired general manager", "MEDIUM", "R-06 owner pay history",
     "$90,000 added back to adjusted EBITDA. Without it, FY2025 adjusted EBITDA is $825,820 and the EV/EBITDA third of the price alone falls $150,000; the DCF falls too."),
    ("Q-07", "Owner loans of $210,000 at 8%", "MEDIUM", "R-07 loan agreements",
     "Counted as debt in net debt. Repaid or forgiven at closing is still to be agreed."),
    ("Q-08", "Gift cards and memberships of $335,000", "MEDIUM", "R-08 liability report with breakage",
     "Not deducted in the base price. Deducted in full it takes $335,000 off."),
    ("Q-09", "Lease consent on a sale", "HIGH", "R-09 all three leases",
     "Without landlord consent a site may not transfer. Not priced: a stop item."),
    ("Q-10", "Liquor license transfer", "MEDIUM", "R-10 license copies and transfer rules",
     "Concession revenue at the affected sites is at risk until counsel confirms."),
    ("Q-11", "Headcount and pay scale not checked against payroll", "LOW", "R-11 pay scale by role",
     f"One point of extra wage inflation lowers FY2027E adjusted EBITDA by about ${v01.WAGE_POINT_FY2027:,}."),
    ("Q-12", "FY2026 is a nine-month management flash", "HIGH", "R-12 monthly results and bank statements",
     "The EV/EBITDA method, one third of the price, applies 5.0x to FY2026E."),
    ("Q-13", "Film rent is 53.0% of admissions against 58.0% at Public Circuit A", "MEDIUM", "R-13 film settlement sheets",
     "Each point of film rent moves the price by about $117,000."),
]


def g(c, line, i, prev=None):
    """Growth of a forecast line in year i (0 = FY2026E) against the year before (FY2025 from history)."""
    cur = F[c][line][i]
    if prev is None:
        prev = F[c][line][i - 1] if i else {"Attendance": H["Attendance"][3]}.get(line)
    return cur / prev - 1


def per(c, num, i):
    return F[c][num][i] / F[c]["Attendance"][i]


def ticket_g(c, i):
    prev = per(c, "Admissions revenue", i - 1) if i else H["Admissions revenue"][3] / H["Attendance"][3]
    return per(c, "Admissions revenue", i) / prev - 1


def percap_g(c, i):
    prev = per(c, "Concession revenue", i - 1) if i else H["Concession revenue"][3] / H["Attendance"][3]
    return per(c, "Concession revenue", i) / prev - 1


def rates(vals):
    vals = [pct(v, sign=True) for v in vals]
    return vals[0] if len(set(vals)) == 1 else ", ".join(vals[:-1]) + " and " + vals[-1]


def ref(key):
    return REF[key]


# ---------- Deal overview ----------

def main_page(M):
    C = M["cases"]
    b = C["base"]
    out = [banner(), header(CRUMB, "ABC Cinemas — deal overview", PILLS),
           callout("Seller-provided, unreconciled.",
                   f"Figures come from the seller's FY2022–FY2025 summary and a nine-month FY2026 flash (status {lab('management_provided_unreconciled')}), "
                   "not yet tied to tax returns, bank statements or the ledger. The price below is an indicative analyst estimate, not an opinion of value.")]
    out.append('<div id="live-slot"></div>')  # the deployed app's case switch and client's price, as on every deal's overview

    blocks = []
    for c in ORDER:
        x = C[c]
        f = F[c]
        lines = [f"Enterprise value {usd(x['ev'])} · {mult(x['ev_x26'])} FY2026E adjusted EBITDA",
                 f"Buyer equity required {usd(x['equity'])} · existing debt stays, no new borrowing"]
        if c != "base":
            lines.append(f"{pct(x['equity'] / b['equity'] - 1, sign=True)} against the base case")
        gap = x["equity"] - m.OFFER
        lines.append(f"{cp('gap', usd(abs(gap)), c)} {cp('dir', 'above' if gap >= 0 else 'below', c)} the client's offer of {cp('price', usd(m.OFFER))} "
                     f"({cp('pct', pct(gap / m.OFFER, sign=True), c)})")
        att = [g(c, "Attendance", i) for i in (1, 2, 3)]
        film = f["Film rental"][1] / f["Admissions revenue"][1]
        concost = f["Concession cost"][1] / f["Concession revenue"][1]
        e29 = f["Adjusted EBITDA"][3]
        items = [
            (f"Attendance grows {pct(g(c, 'Attendance', 0), True)} in FY2026E, then {rates(att)}:",
             f"from 410,000 in FY2025 to {f['Attendance'][3]:,} in FY2029E. Ticket price {rates([ticket_g(c, i) for i in (1, 2, 3)])} a year from FY2027E; "
             f"concession spend per patron {rates([percap_g(c, i) for i in (1, 2, 3)])}."),
            (f"Film rental {pct(film)} of admissions and concession cost {pct(concost, d=2 if round(concost * 1000) % 10 else 1)} of concession sales from FY2027E:",
             f"revenue reaches {usd(f['Total revenue'][3])} and adjusted EBITDA {usd(e29)} ({pct(e29 / f['Total revenue'][3])}) in FY2029E, with net income of {usd(f['Net income'][3])}."),
            ("Three methods, one third each:",
             f"DCF {usd(x['dcf_ev'])} (14.0% discount rate, 1.5% terminal growth); 5.0x FY2026E adjusted EBITDA {usd(x['eve_ev'])}; "
             f"$330,000 a screen {usd(x['screen_ev'])}. Weighted enterprise value {usd(x['ev'])}."),
            ("Deductions of $2,705,000:",
             f"net debt of {usd(m.NET_DEBT)}, half of the $990,000 projector catch-up and the $120,000 rise in film rent payable. "
             "Gift cards of $335,000 are not deducted (Q-08)."),
        ]
        if c == "base":
            items.append(("No buyer savings:", "this is the value of ABC Cinemas on its own. FY2026E is the seller's flash cut back by us and is the same in all three cases."))
        elif c == "bull":
            items.append(("Includes buyer savings:", "the lower film rental and concession cost come from Buyer Co.'s booking and purchasing, so the gap to the base case is value the buyer would create, not value the seller owns."))
        else:
            items.append(("Only the DCF moves:", "the EV/EBITDA and per-screen methods use FY2026E and the screen count, which are the same in every case."))
        blocks.append(case_block(c, f"{m.CASE_NAME[c]} case · price for 100% of ABC Cinemas · equity value", usd(x["equity"]), lines,
                                 f"What the {c} price assumes", items))
    out.append(section("price-h", "Indicative price · base, bull and bear cases", "\n".join(blocks) + "\n" + note(
        "The three cases differ in attendance, ticket and concession growth, film rental and concession cost from FY2027E. Because the EV/EBITDA and "
        "per-screen methods rest on FY2026E and the screen count, only the DCF third of the price moves between cases. As a cross-check, valuing the "
        f"terminal year at 5.0x FY2029E EBITDA instead of 1.5% growth gives a DCF-only equity value of {usd(M['dcf_exit'][2][2])} in the base case "
        f"(<a href=\"Model.dc.html\" style=\"font-weight: 600\">Valuation and model</a>). The model review found that the DCF and net debt are dated a year apart, "
        f"which overstates the price by about {usd(abs((b['dcf_ev'] + F['base']['Unlevered free cash flow'][0]) / 1.14 - b['dcf_ev']) / 3)} (finding 1). "
        f"All three prices: {WP} · {lab('requires_verification')}"), link=("Model.dc.html", "Open the model"), gap=14, pad=20))

    rows = []
    for c in ORDER:
        x = C[c]
        gap = x["equity"] - m.OFFER
        rows.append((f"{m.CASE_NAME[c]} case", [Cell(money(x["equity"]), {"data-cpk": c}), money(x["equity"]), Cell(money(m.OFFER), {"data-cp": "price"}),
                                               Cell(money(gap), {"data-cp": "sgap", "data-of": c}), Cell(pct(gap / m.OFFER, True), {"data-cp": "pct", "data-of": c})],
                     {"bold": c == "base", "swatch": c}))
    implied_ev = m.OFFER + m.DEDUCTIONS
    buy = "\n".join([
        chart_stub("ffm"),
        note('Bar runs from the bear case to the bull case; the dark mark is the base case. Each method\'s range is on <a href="Model.dc.html" style="font-weight: 600">Valuation and model</a>.'),
        table(["Our price · equity value", "Buyer equity required", "Client's offer", "Our price less offer", "Difference"], rows, est={0, 1, 3, 4}, first="Case"),
        note(f"<b>Client's offer.</b> Buyer Co. indicated about {usd(m.OFFER)} for 100% of the equity, with the existing debt staying in the business "
             f"(offer email, {lab('fictional_scenario')}). Adding back the {cp('', usd(m.DEDUCTIONS), key='nd', data_label='deductions')} of deductions, the offer of "
             f"{cp('price', usd(m.OFFER))} implies an enterprise value of {cp('ev', usd(implied_ev))}, or {cp('evx', mult(implied_ev / F['base']['Adjusted EBITDA'][0]))} FY2026E adjusted EBITDA of "
             f"{cp('', usd(F['base']['Adjusted EBITDA'][0]), key='ebitda', data_label='FY2026E adjusted EBITDA')}, against {mult(b['ev_x26'])} in our base case"
             f"{fixed(f' ({mult(implied_ev / m.ADJ_EBITDA_2025)} FY2025 against {mult(b['ev_x25'])})')}. "
             f"Our bear case is {cp('gap', usd(C['bear']['equity'] - m.OFFER), 'bear')} {cp('dir', 'above', 'bear')} the offer."),
        note(f"<b>Debt and funding.</b> Existing debt stays with the business and is repaid on its schedule: {usd(m.NET_DEBT)} of net debt is deducted from enterprise value. "
             f"No acquisition borrowing or fees are assumed, so buyer equity required equals the price. If the net debt were repaid at closing instead, the buyer would fund "
             f"{usd(M['repay']['base'][1])} in the base case. "
             + fixed(f"Buying at the offer and selling at 5.0x FY2029E EBITDA returns {mult(M['returns']['offer']['rows'][2][1]['base'][1], 2)} the money in the base case "
                     f"({pct(M['returns']['offer']['rows'][2][1]['base'][2])} a year), after paying for the projectors.")),
        note(f"<b>EBITDA basis.</b> Adjusted EBITDA puts Site 1 rent at market (−$180,000), adds back above-market owner pay (+$90,000) and removes the one-time insurance receipt "
             f"(−$120,000): FY2025 adjusted EBITDA is {usd(m.ADJ_EBITDA_2025)} against {usd(H['Reported EBITDA'][3])} reported. FY2026E of "
             f"{usd(F['base']['Adjusted EBITDA'][0])} is the seller's nine-month flash cut back by us (Q-12). {WP} · {lab('requires_verification')}"),
    ])
    out.append(section("buy-h", "Our price against the client's price · buyer equity required · $", buy, link=("Dashboard.dc.html", "Open the adjustable dashboard")))

    out.append(section("why-h", "Acquisition rationale", body(
        "Buyer Co. runs 22 screens on Long Island and in Connecticut and wants to add ABC Cinemas' 18 screens in Northern NJ, lower Westchester and Central NJ. "
        "The trade areas do not overlap, so no site is expected to close.") + "\n" + note(
        f"Buyer Co. profile and seller teaser · {lab('fictional_scenario')}. Savings in film booking and purchasing are expected but appear only in the bull case, not in the standalone price.")))

    h = H
    tiles = [
        kpi("Revenue", "$9.45m", f"{pct(h['Total revenue'][3] / h['Total revenue'][2] - 1, True)} vs FY2024 · admissions 54.7%, concessions 39.5%, other 5.9%", "Seller financial summary · management_provided_unreconciled"),
        kpi("Adjusted EBITDA", "$916k", f"{pct(h['Adjusted EBITDA'][3] / h['Total revenue'][3])} margin · reported $1.13m, {pct(h['Reported EBITDA'][3] / h['Total revenue'][3])} · rent at market, owner pay, insurance (Q-02, Q-05, Q-06)", "QoE bridge · requires_verification", True),
        kpi("Attendance", "410,000", f"{pct(h['Attendance'][3] / h['Attendance'][2] - 1, True)} vs FY2024 while US box office is about 24% below 2019 (Q-01)", "Seller financial summary · requires_verification", True),
        kpi("Net debt", "$2.09m", f"Debt $2.52m less cash $430k · {mult(m.NET_DEBT / m.ADJ_EBITDA_2025)} adjusted EBITDA · owner loans $210k included (Q-07)", "Dec 31, 2025 balance sheet · management_provided_unreconciled"),
        kpi("Film rent payable", "$410k", "Up from $290k a year earlier · the $120k rise is deducted from the price (Q-03)", "Dec 31, 2025 balance sheet · management_provided_unreconciled", True),
        kpi("Model checks", f"{sum(p for _, p in M['checks'])} / {len(M['checks'])}", "All statements tie · 4 findings from the model review", f"{NAME} · Checks"),
    ]
    out.append(section("kpi-h", "Financial snapshot · FY2025 (year ended Dec 31, 2025)", kpi_grid(tiles)).replace(
        'style="background: #FFFFFF; border: 1px solid #E3E6EB; border-radius: 10px; padding: 18px; display: flex; flex-direction: column; gap: 10px"',
        'style="display: flex; flex-direction: column; gap: 12px"', 1))

    gates = "\n".join([gate("G1", "Data and privacy", "NDA, data room access list, no personal data in working files · 0 of 3 done", "Open"),
                       gate("G2", "Historical inputs", "Revenue to tax returns, cash to bank statements, admissions by title (Q-01) · 0 of 3", "Pending"),
                       gate("G3", "Adjustments and valuation", "Rent opinion, payable aging, projector survey, gift cards, FY2026 reconciliation · 0 of 5", "Not started"),
                       gate("G4", "Release to investment committee", "Blocked until G1–G3 close and every HIGH item is closed or priced", "Locked")])
    facts = "\n".join([
        '<div style="display: flex; align-items: baseline; gap: 8px"><span style="font-size: 30px; font-weight: 700; ' + MONO + '">0 / 15</span><span style="color: #475467">seller facts reviewed</span></div>',
        '<div role="img" aria-label="15 seller facts, none reviewed" style="display: flex; height: 14px; border-radius: 7px; overflow: hidden; background: #EEF0F3"></div>',
        '<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; font-size: 13px">\n<span>Facts in the register · 36</span>\n<span>Market facts with a source · 21</span>\n'
        f'<span>QoE items open · {len(QOE)}</span>\n<span>High priority · {sum(q[2] == "HIGH" for q in QOE)}</span>\n</div>',
        note("Market facts point to one of 19 cited sources. Every seller fact stays management_provided_unreconciled until tax returns, bank statements and the ledger arrive."),
    ])
    out.append(row_of(section("gates-h", "Approval gates", gates, link=("Approvals.dc.html", "Open queue"), gap=12, flex="1 1 360px"),
                      section("ev-h", "Fact review", facts, link=("Evidence.dc.html", "Open register"), gap=14, flex="1 1 360px")))

    k = lambda v: money(v / 1000)
    hist = table(m.HIST, [
        ("Revenue", [k(v) for v in h["Total revenue"]]),
        ("Reported EBITDA", [k(v) for v in h["Reported EBITDA"]]),
        ("Adjusted EBITDA", [k(v) for v in h["Adjusted EBITDA"]], {"bold": True}),
        ("Adjusted EBITDA margin", [pct(a / b_) for a, b_ in zip(h["Adjusted EBITDA"], h["Total revenue"])]),
        ("Attendance, thousands", [k(v) for v in h["Attendance"]]),
    ], min_width=520) + "\n" + note("Adjusted EBITDA puts Site 1 rent at market every year, adds back $90,000 of owner pay and removes the FY2025 insurance receipt. FY2022 lost money at the EBITDA line; the margin has risen every year since.")
    exc = "\n".join(exception(q[2], f"{q[0]}: {q[1]}", q[4]) for q in QOE if q[2] == "HIGH")
    out.append(row_of(section("sc-h", "History · $ thousands", hist, link=("Financials.dc.html", "Open financials"), gap=12, flex="1 1 420px"),
                      section("ex-h", "Open exceptions", exc, flex="1 1 360px")))

    return out


# ---------- Financials ----------

def statement_table(c, M, show_hist=True):
    """Income statement, cash flow and balance sheet for one case, FY2025 and FY2026E to FY2029E."""
    C = M["cases"][c]
    inc, cf, bs = C["inc"], C["cf"], C["bs"]
    est = {1, 2, 3, 4}
    neg = lambda xs: [money(-v) for v in xs]
    pos = lambda xs: [money(v) for v in xs]
    h = lambda key: money(H[key][3])
    rows = [("group", "Income statement"),
            ("Admissions revenue", [h("Admissions revenue")] + pos(inc["Admissions revenue"])),
            ("Concession revenue", [h("Concession revenue")] + pos(inc["Concession revenue"])),
            ("Other revenue", [h("Other revenue")] + pos(inc["Other revenue"])),
            ("Total revenue", [h("Total revenue")] + pos(inc["Total revenue"]), {"bold": True}),
            ("Revenue growth", [pct(H["Total revenue"][3] / H["Total revenue"][2] - 1)] + [pct(inc["Total revenue"][i] / (inc["Total revenue"][i - 1] if i else H["Total revenue"][3]) - 1) for i in range(4)]),
            ("Film rental", [money(-H["Film rental"][3])] + neg(inc["Film rental"])),
            ("Concession cost", [money(-H["Concession cost"][3])] + neg(inc["Concession cost"])),
            ("Operating expenses, normalized", [money(-4930000)] + neg(inc["Operating expenses (normalized)"])),
            ("Adjusted EBITDA", [money(m.ADJ_EBITDA_2025)] + pos(inc["Adjusted EBITDA"]), {"bold": True}),
            ("Adjusted EBITDA margin", [pct(m.ADJ_EBITDA_2025 / H["Total revenue"][3])] + [pct(a / b) for a, b in zip(inc["Adjusted EBITDA"], inc["Total revenue"])]),
            ("Depreciation and amortization", ["n/a"] + neg(inc["Depreciation and amortization"])),
            ("Interest", ["n/a"] + neg(inc["Interest"])),
            ("Tax at 27%", ["n/a"] + neg(inc["Tax at 27%"])),
            ("Net income", ["n/a"] + pos(inc["Net income"]), {"bold": True}),
            ("group", "Cash flow statement"),
            ("Net income", ["n/a"] + pos(cf["Net income"])),
            ("Depreciation and amortization", ["n/a"] + pos(cf["Depreciation and amortization"])),
            ("Change in working capital", ["n/a"] + pos(cf["Change in working capital"])),
            ("Cash from operations", ["n/a"] + pos(cf["Cash from operations"]), {"bold": True}),
            ("Capex, 3.5% of revenue", ["n/a"] + pos(cf["Capex"])),
            ("Debt repaid", ["n/a"] + pos(cf["Debt repaid"])),
            ("Net change in cash", ["n/a"] + pos(cf["Net change in cash"]), {"bold": True}),
            ("Closing cash", [money(430000)] + pos(cf["Closing cash"])),
            ("Unlevered free cash flow", ["n/a"] + pos(cf["Unlevered free cash flow"])),
            ("group", "Balance sheet at Dec 31"),
            ("Cash", [money(430000)] + pos(bs["Cash"])),
            ("Receivables, inventory and prepaid", [money(355000)] + [money(a + b + d) for a, b, d in zip(bs["Receivables"], bs["Inventory"], bs["Prepaid expenses"])]),
            ("Property and equipment, net", [money(2900000)] + pos(bs["Property and equipment, net"])),
            ("Total assets", [money(3685000)] + pos(bs["Total assets"]), {"bold": True}),
            ("Payables and accrued expenses", [money(670000)] + [money(a + b) for a, b in zip(bs["Film rent and trade payables"], bs["Accrued expenses"])]),
            ("Gift cards and memberships", [money(335000)] + pos(bs["Gift cards and memberships"])),
            ("Debt", [money(2520000)] + pos(bs["Debt"])),
            ("Owners' equity", [money(160000)] + pos(bs["Owners' equity"])),
            ("Total liabilities and equity", [money(3685000)] + pos(bs["Total liabilities and equity"]), {"bold": True}),
            ]
    return table(["FY2025", *m.YEARS], rows, est=est, min_width=860)


def financials_page(M):
    C = M["cases"]
    out = [banner(), header(CRUMB + " / Financials and QoE", "Financials and quality of earnings", PILLS,
                       button=["Export Data Pack", "Download the price model", "Open the price model"]),
           callout("All figures are from the seller and unreconciled.",
                   f"{lab('management_provided_unreconciled')} Nothing here has been tied to tax returns, bank statements or the ledger. Forecast columns are analyst estimates in the base case unless marked.")]
    tiles = [
        kpi("FY2025 revenue", "$9.45m", "+10.1% vs FY2024 · four-year growth from $6.26m", "Seller financial summary · management_provided_unreconciled"),
        kpi("FY2025 adjusted EBITDA", "$916k", "9.7% margin · $210k below reported (QoE bridge)", "QoE bridge · requires_verification", True),
        kpi("FY2026E adjusted EBITDA", "$1.13m", f"{pct(F['base']['Adjusted EBITDA'][0] / m.ADJ_EBITDA_2025 - 1, True)} on FY2025 · nine-month flash cut back by us (Q-12)", "Management flash · requires_verification", True),
        kpi("Net debt", "$2.09m", "Four loans $2.52m less cash $430k · about $405k repaid a year", "Dec 31, 2025 balance sheet · management_provided_unreconciled"),
    ]
    out.append(kpi_grid(tiles))

    years = m.HIST + m.YEARS
    rev = H["Total revenue"] + F["base"]["Total revenue"]
    eb = H["Adjusted EBITDA"] + F["base"]["Adjusted EBITDA"]
    chart_rows = [(y, [money(r), money(e), "Actual" if i < 4 else "Forecast"], {"left_cells": False}) for i, (y, r, e) in enumerate(zip(years, rev, eb))]
    charts = "\n".join([
        '<div style="display: flex; flex-wrap: wrap; gap: 16px">',
        f'<div style="flex: 1 1 420px; min-width: 0"><span style="font-size: 13px; font-weight: 600">Revenue, $</span>{chart_stub("rev")}</div>',
        f'<div style="flex: 1 1 420px; min-width: 0"><span style="font-size: 13px; font-weight: 600">Adjusted EBITDA, $</span>{chart_stub("ebitda")}</div>',
        "</div>",
        f'<div aria-labelledby="ch-rev-h">{h3("Figures behind the two charts", "ch-rev-h")}',
        table(["Revenue", "Adjusted EBITDA", "Basis"], chart_rows, est=set(), min_width=520, first="Year"),
        "</div>",
        note(f"Lighter bars are forecast years in the base case. Forecast EBITDA is on the adjusted basis. {WP}"),
    ])
    out.append(section("rev-h", "Revenue and adjusted EBITDA · FY2022 to FY2029E · base case", charts, link=("Model.dc.html", "Open the forecasts")))

    # One block per case; the live app's case switch shows one at a time (without it all three show, as on the canvas).
    blocks = []
    for c in ORDER:
        x = C[c]
        gap = x["equity"] - m.OFFER
        head = body(f"<b>{m.CASE_NAME[c]} case.</b> Price {cp('', usd(x['equity']), key=c)}, {cp('gap', usd(abs(gap)), c)} {cp('dir', 'above' if gap >= 0 else 'below', c)} "
                    f"the client's offer of {cp('price', usd(m.OFFER))} ({cp('pct', pct(gap / m.OFFER, sign=True), c)}). FY2029E adjusted EBITDA {usd(F[c]['Adjusted EBITDA'][3])}.")
        hid = "" if c == "base" else " hidden"
        blocks.append(f'<div data-case="{c}"{hid} style="display: flex; flex-direction: column; gap: 10px">\n{head}\n{statement_table(c, M)}\n</div>')
    out.append(section("fcase-h", "Forecast by case · FY2025 and FY2026E to FY2029E · $", "\n".join(blocks) + "\n" + note(
        f"Shaded columns are analyst estimates. In the live app the case switch at the top of the page picks the case. FY2025 is the seller's figure and is the same in every case. {WP} › Statements"),
        link=("Model.dc.html", "Open the model")))

    hh = H
    unit = lambda a, b: [f"{x / y:.2f}" for x, y in zip(hh[a], hh[b])]
    hist = table(m.HIST, [
        ("group", "Drivers"),
        ("Attendance", [f"{v:,}" for v in hh["Attendance"]]),
        ("Average ticket, $", unit("Admissions revenue", "Attendance")),
        ("Concession spend per patron, $", unit("Concession revenue", "Attendance")),
        ("group", "Income statement"),
        ("Admissions revenue", [money(v) for v in hh["Admissions revenue"]]),
        ("Concession revenue", [money(v) for v in hh["Concession revenue"]]),
        ("Other revenue", [money(v) for v in hh["Other revenue"]]),
        ("Total revenue", [money(v) for v in hh["Total revenue"]], {"bold": True}),
        ("Revenue growth", ["n/a"] + [pct(hh["Total revenue"][i] / hh["Total revenue"][i - 1] - 1) for i in (1, 2, 3)]),
        ("Film rental", [money(-v) for v in hh["Film rental"]]),
        ("Film rental % of admissions", [pct(a / b) for a, b in zip(hh["Film rental"], hh["Admissions revenue"])]),
        ("Concession cost", [money(-v) for v in hh["Concession cost"]]),
        ("Concession cost % of concession sales", [pct(a / b) for a, b in zip(hh["Concession cost"], hh["Concession revenue"])]),
        ("Gross profit", [money(v) for v in hh["Gross profit"]], {"bold": True}),
        ("Operating expenses", [money(-v) for v in hh["Operating expenses"]]),
        ("Reported EBITDA", [money(v) for v in hh["Reported EBITDA"]], {"bold": True}),
        ("Reported EBITDA margin", [pct(a / b) for a, b in zip(hh["Reported EBITDA"], hh["Total revenue"])]),
    ], min_width=720)
    out.append(section("hist-h", "Seller history · FY2022 to FY2025 · $", lead(
        "As the seller reports it. Attendance has grown every year, while US box office in 2025 was still about 24% below 2019 (S1, S3).")
        + "\n" + hist + "\n" + note(f"Seller financial summary FY2022–FY2025 · {lab('management_provided_unreconciled')} · {WP} › History")))

    bridge = table(m.HIST, [
        ("Reported EBITDA", [money(v) for v in hh["Reported EBITDA"]], {"bold": True}),
        ("Site 1 rent to market (Q-02)", [money(v) for v in hh["Related-party rent to market"]]),
        ("Owner pay above market, added back (Q-06)", [money(v) for v in hh["Owner pay above market (added back)"]]),
        ("Insurance receipt removed (Q-05)", [money(v) for v in hh["Insurance proceeds (one-time)"]]),
        ("Adjusted EBITDA", [money(v) for v in hh["Adjusted EBITDA"]], {"bold": True}),
        ("Adjusted EBITDA margin", [pct(a / b) for a, b in zip(hh["Adjusted EBITDA"], hh["Total revenue"])]),
        ("Change from reported", [money(a - b) for a, b in zip(hh["Adjusted EBITDA"], hh["Reported EBITDA"])]),
    ], est={3}, min_width=720)
    out.append(section("qoe-h", "Quality-of-earnings bridge · FY2022 to FY2025 · $", bridge + "\n" + note(
        f"Rent: XYZ Realty, a related party, charges $380,000 at Site 1 against a market estimate of $560,000; the gap grew $10,000 a year. Owner pay: the owner draws about $90,000 more than a hired general manager would cost ({lab('illustrative_assumption')}). "
        f"Insurance: $120,000 of FY2025 other revenue was a one-time receipt. At 5.0x, the $210,000 FY2025 gap between reported and adjusted EBITDA is worth about $1,050,000 of enterprise value. {lab('requires_verification')}")))

    # Interactive charts (deployed app): the panel reads the steps from these two tables' markup; without it, the tables show.
    step = lambda k, kind, sign=1, label=None: {"tr": dict({"data-k": k, "data-step": kind, "data-sign": sign}, **({"data-label": label} if label else {}))}
    pnl_rows = [
        ("Total revenue", [money(v) for v in H["Total revenue"]], dict(step("rev", "total", label="Revenue"), bold=True)),
        ("Film rental", [money(v) for v in H["Film rental"]], step("film", "delta", -1)),
        ("Concession cost", [money(v) for v in H["Concession cost"]], step("conc", "delta", -1)),
        ("Operating expenses", [money(v) for v in H["Operating expenses"]], step("opex", "delta", -1)),
        ("Reported EBITDA", [money(v) for v in H["Reported EBITDA"]], dict(step("rep", "sub"), bold=True)),
        ("Related-party rent to market", [money(v) for v in H["Related-party rent to market"]], step("rent", "delta", label="Rent to market")),
        ("Owner pay above market", [money(v) for v in H["Owner pay above market (added back)"]], step("owner", "delta", label="Owner pay")),
        ("Insurance proceeds, one-time", [money(v) for v in H["Insurance proceeds (one-time)"]], step("ins", "delta", label="Insurance, one-time")),
        ("Adjusted EBITDA", [money(v) for v in H["Adjusted EBITDA"]], dict(step("adj", "total"), bold=True)),
    ]
    cfb = M["cases"]["base"]["cf"]
    cf_rows = [
        ("Net income", [money(v) for v in cfb["Net income"]], dict(step("ni", "total"), bold=True)),
        ("Depreciation and amortization", [money(v) for v in cfb["Depreciation and amortization"]], step("da", "delta")),
        ("Cash from operations", [money(v) for v in cfb["Cash from operations"]], dict(step("cfo", "sub"), bold=True)),
        ("Capex", [money(v) for v in cfb["Capex"]], step("capex", "delta", label="Fixed assets")),
        ("Debt repaid", [money(v) for v in cfb["Debt repaid"]], step("debt", "delta")),
        ("Net change in cash", [money(v) for v in cfb["Net change in cash"]], dict(step("net", "total"), bold=True)),
    ]
    viz = ('<div id="fy26-viz" style="display: flex; flex-direction: column; gap: 12px">\n<div data-viz-static style="display: flex; flex-direction: column; gap: 12px">\n'
           + table(m.HIST, pnl_rows, table_attrs={"data-viz": "pnl", "data-cols": "Year", "data-title": "Seller income statement to adjusted EBITDA"},
                   head_attrs=[{"data-col": y} for y in m.HIST], min_width=640, first="Line · $")
           + "\n" + table(m.YEARS, cf_rows, est={0, 1, 2, 3}, table_attrs={"data-viz": "cf", "data-col": m.YEARS[0],
                                                                              "data-title": f"From net income to the change in cash, {m.YEARS[0]}, base case"},
                           min_width=640, first="Base case · $")
           + "\n</div>\n</div>")
    out.append(section("viz-h", "Charts · from revenue to adjusted EBITDA, and from net income to cash · $", viz + "\n" + note(
        f"In the live app these tables become charts: pick a year, show dollars or % of revenue, and see the cash bridge or sources and uses. "
        f"Seller figures as reported (management_provided_unreconciled); the cash flow is the base-case forecast. {WP} › History, Statements"),
        link=("Model.dc.html", "Open the model")))

    issues = text_table(["ID", "Issue", "Priority", "Asked for", "Effect on the price"],
                        [(q[0], esc(q[1]), chip(q[2], q[2]), esc(q[3]), esc(q[4])) for q in QOE], min_width=900)
    out.append(section("qi-h", "Quality-of-earnings issues", issues + "\n" + note(
        f"{len(QOE)} open, {sum(q[2] == 'HIGH' for q in QOE)} HIGH. Requests R-01 to R-13 are drafted on the Documents screen and not yet sent. Price effects are worked out on the base case."),
        link=("Documents.dc.html", "Open the request list")))

    bs = table(["Amount"], [
        ("Cash", [money(430000)]), ("Receivables", [money(95000)]), ("Inventory, concession stock", [money(120000)]), ("Prepaid expenses", [money(140000)]),
        ("Property and equipment, net", [money(2900000)]), ("Total assets", [money(3685000)], {"bold": True}),
        ("Film rent and trade payables (Q-03)", [money(410000)]), ("Accrued expenses", [money(260000)]), ("Gift cards and memberships (Q-08)", [money(335000)]),
        ("Debt", [money(2520000)]), ("Total liabilities", [money(3525000)], {"bold": True}), ("Owners' equity, book", [money(160000)], {"bold": True}),
    ], min_width=420, first="Dec 31, 2025")
    debt = text_table(["Loan", "Balance", "Rate", "Repaid a year", "FY2026E interest"],
                      [(n, f'<span style="{MONO}">{money(b)}</span>', f'<span style="{MONO}">{r * 100:.2f}%</span>', f'<span style="{MONO}">{money(p) if p else "none"}</span>', f'<span style="{MONO}">{money(b * r)}</span>') for n, b, r, p in m.DEBT]
                      + [("Gross debt", f'<span style="{MONO}">{money(2520000)}</span>', "", f'<span style="{MONO}">{money(405000)}</span>', f'<span style="{MONO}">{money(sum(b * r for _, b, r, _ in m.DEBT))}</span>'),
                         ("Net debt, after cash of 430,000", f'<span style="{MONO}">{money(m.NET_DEBT)}</span>', "", "", "")], min_width=640)
    likes = text_table(["Debt-like item", "Amount", "In the base price?"], [
        ("Loans, net of cash", f'<span style="{MONO}">{money(m.NET_DEBT)}</span>', "Yes, deducted"),
        ("Projector catch-up, 11 × $90,000 (Q-04)", f'<span style="{MONO}">{money(m.CATCHUP)}</span>', "Half, $495,000"),
        ("Rise in film rent payable (Q-03)", f'<span style="{MONO}">{money(m.WC_ADJ)}</span>', "Yes, in full"),
        ("Gift cards and memberships (Q-08)", f'<span style="{MONO}">{money(m.GIFT_CARDS)}</span>', "No. Open decision; see the grid on Valuation and model"),
    ], min_width=640)
    out.append(section("bs-h", "Balance sheet, debt and debt-like items · Dec 31, 2025 · $", "\n".join([
        '<div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">', f'<div style="flex: 1 1 380px; min-width: 0">{bs}</div>',
        f'<div style="flex: 2 1 520px; min-width: 0; display: flex; flex-direction: column; gap: 10px">{debt}\n{likes}</div>', "</div>",
        note(f"Debt balances are not yet agreed to lender statements. Owner loans are counted as debt until the seller says whether they are repaid or forgiven at closing (Q-07). {lab('management_provided_unreconciled')}")])))

    cost = table(["Amount", "Share"], [(n, [money(v), pct(v / 4930000)]) for n, v, _ in m.COST_BASE] + [("Total, normalized", [money(4930000), "100.0%"], {"bold": True})], min_width=420, first="FY2025 cost")
    out.append(section("cost-h", "Operating cost base · FY2025 normalized · $", cost + "\n" + note(
        "Rent is $1,380,000 at market (reported $1,200,000) and general and administrative is $290,000 after taking out $90,000 of above-market owner pay (reported $380,000). "
        "In the forecast, payroll grows with 3.5% wage inflation plus 40% of attendance growth; other costs rise 2.5% to 5% a year. Wage floors: Workforce screen.")))

    rows = []
    for c in ORDER:
        f = F[c]
        rows.append(("group", f"{m.CASE_NAME[c]} case · equity value {usd(C[c]['equity'])}"))
        rows += [("Attendance growth", [pct(g(c, "Attendance", i), True) for i in range(4)]),
                 ("Revenue", [money(v) for v in f["Total revenue"]]),
                 ("Adjusted EBITDA", [money(v) for v in f["Adjusted EBITDA"]], {"bold": c == "base"}),
                 ("Adjusted EBITDA margin", [pct(a / b) for a, b in zip(f["Adjusted EBITDA"], f["Total revenue"])]),
                 ("Net income", [money(v) for v in f["Net income"]]),
                 ("Unlevered free cash flow", [money(v) for v in f["Unlevered free cash flow"]]),
                 ("Closing cash", [money(v) for v in C[c]["cf"]["Closing cash"]])]
    out.append(section("fc-h", "Forecast by case · FY2026E to FY2029E · $", lead(
        "FY2026E is the seller's nine-month flash cut back by us and is the same in all three cases; the cases part from FY2027E. Full income statements, cash flows and balance sheets for each case are on Valuation and model.")
        + "\n" + table(m.YEARS, rows, est={0, 1, 2, 3}, min_width=760) + "\n" + note(
        f"Debt at year end is the same in every case: $2,115,000, $1,710,000, $1,305,000 and $940,000, as the loans are repaid on schedule. {WP} · {lab('illustrative_assumption')}"),
        link=("Model.dc.html", "Open the case statements")))

    data_checks = M["checks"][:16]
    chk = text_table(["Check", "Result"], [(esc(t), pill("Pass" if p else "FAIL")) for t, p in data_checks], min_width=640)
    out.append(section("chk-h", "Integrity checks · seller data", chk + "\n" + note(
        f"{sum(p for _, p in data_checks)} of {len(data_checks)} pass. The forecast, valuation and v02 statement checks are on Valuation and model ({sum(p for _, p in M['checks'])} of {len(M['checks'])} in all)."),
        link=("Model.dc.html", "Open model checks")))

    out.append(section("ref-h", "Workpaper references", refs([
        ("FY2025 total revenue", usd(9450000), ref("h-rev@3"), "410,000 admissions at $12.60, concession spend of $9.10 a patron, plus $553,000 other revenue."),
        ("FY2025 reported EBITDA", usd(1125820), ref("h-rep@3"), "Revenue less film rental, concession cost and operating expenses as the seller reports them."),
        ("FY2025 adjusted EBITDA", usd(915820), ref("h-adj@3"), "Reported EBITDA, rent at market, owner pay added back, insurance receipt removed."),
        ("Net debt at Dec 31, 2025", usd(m.NET_DEBT), ref("nd"), "Four loans of $2,520,000 less cash of $430,000."),
        ("Normalized cost base", usd(4930000), ref("costbase"), "Reported operating expenses +$180,000 rent −$90,000 owner pay."),
    ], NAME)))
    return out


# ---------- Valuation and model ----------

def model_page(M):
    C = M["cases"]
    b = C["base"]
    out = [banner(), header(CRUMB + " / Valuation and model", "Valuation and model", PILLS, button=["Export Data Pack", "Download the price model"])]
    ff = M["football"]
    basis = {"Indicative price": "Equal-weighted average of the three methods, bear to bull case",
             "DCF": "FY2027E to FY2029E free cash flow at 14.0%, bear to bull case",
             "EV / EBITDA": "4.0x to 6.0x FY2026E adjusted EBITDA, base 5.0x",
             "Per screen": "$250K to $400K per screen, base $330K",
             "Adviser range": "3.0x to 6.0x FY2025 adjusted EBITDA (published rule of thumb)"}
    rows = [(k, [money(v[0]), money(v[1]) if v[1] is not None else "None", money(v[2]), Text(basis[k])], {"bold": k == "Indicative price"}) for k, v in ff.items()]
    rows.append(("Client's offer", [Cell(money(m.OFFER), {"data-cp": "price"}) for _ in range(3)] + [Text("Offer for 100% of the equity")]))
    fftable = table(["Low", "Base", "High", "Basis"], rows, min_width=760, first="Method")
    implied = m.OFFER + m.DEDUCTIONS
    ffsec = "\n".join([
        '<p id="ff-summary" style="margin: 0; font-size: 13px; color: #475467">summary</p>',
        legend([("range", "Low to high"), ("base", "Base case"), ("adviser", "Published adviser range"), ("client", "Client's offer")]),
        chart_stub("ff"),
        f'<div aria-labelledby="ch-ff-h">{h3("Range by method", "ch-ff-h")}\n{fftable}\n</div>',
        note(f"Whole dollars, equity value for 100% of ABC Cinemas. Low and high come from the bear and bull cases and the method settings. The offer of {cp('price', usd(m.OFFER))} implies an enterprise value of "
             f"{cp('ev', usd(implied))}, or {cp('evx', mult(implied / F['base']['Adjusted EBITDA'][0]))} FY2026E adjusted EBITDA of {cp('', usd(F['base']['Adjusted EBITDA'][0]), key='ebitda', data_label='FY2026E adjusted EBITDA')}, "
             f"once the {cp('', usd(m.DEDUCTIONS), key='nd', data_label='deductions')} of deductions is added back. The adviser range applies the published "
             f"3x to 6x rule of thumb to FY2025 adjusted EBITDA and is for context only (S18). {WP} › Football field"),
    ])
    out.append(section("ff-h", "Price range by method · equity value · $", ffsec, gap=12))

    cols = [m.CASE_NAME[c] for c in ORDER]
    v = lambda key: [money(C[c][key]) for c in ORDER]
    price = table(cols, [
        ("group", "Enterprise value by method"),
        ("DCF, 14.0% and 1.5% terminal growth", v("dcf_ev")),
        ("EV/EBITDA, 5.0x FY2026E adjusted EBITDA", v("eve_ev")),
        ("Per screen, $330,000 × 18", v("screen_ev")),
        ("Weighted enterprise value, one third each", v("ev"), {"bold": True}),
        ("group", "Bridge to equity value"),
        ("Less net debt", [money(-m.NET_DEBT)] * 3),
        ("Less half of the projector catch-up", [money(-495000)] * 3),
        ("Less the rise in film rent payable", [money(-m.WC_ADJ)] * 3),
        ("Indicative price · equity value", [Cell(money(C[c]["equity"]), {"data-cpk": c}) for c in ORDER], {"bold": True, "dark": {0}}),
        ("group", "Equity value by method"),
        ("DCF", v("dcf_eq")), ("EV/EBITDA", v("eve_eq")), ("Per screen", v("screen_eq")),
        ("group", "Cross-checks"),
        ("EV / FY2025 adjusted EBITDA", [mult(C[c]["ev_x25"]) for c in ORDER]),
        ("EV / FY2026E adjusted EBITDA", [mult(C[c]["ev_x26"]) for c in ORDER]),
        ("EV / FY2025 revenue", [mult(C[c]["ev"] / 9450000, 2) for c in ORDER]),
        ("Terminal value share of the DCF", [pct(C[c]["dcf"]["tv_share"], d=0) for c in ORDER]),
        ("Client's offer", [Cell(money(m.OFFER), {"data-cp": "price"}) for _ in ORDER]),
        ("Our price less the offer", [Cell(money(C[c]["vs_offer"]), {"data-cp": "sgap", "data-of": c}) for c in ORDER]),
    ], est={0, 1, 2}, min_width=720)
    out.append(section("price-h", "Indicative price by case · analyst estimate · $", price + "\n" + note(
        "Standalone value: the base case has no buyer savings. The bull case's lower film rental and concession cost come from Buyer Co.'s booking and purchasing. "
        "The multiple and per-screen figure sit inside published ranges (3x to 6x EBITDA, $200,000 to $500,000 a screen, S18) and were not changed to meet the offer. "
        f"Base EV is {mult(b['ev_x25'])} FY2025 adjusted EBITDA, just above the 6x top of the rule of thumb, so the base is not conservative. {WP} › Valuation"),
        link=("Dashboard.dc.html", "Open the dashboard")))

    mx_parts = [lead("How the price moves with each multiple and its FY2027E driver, the first year the cases differ. Bold rows are the bear, base and bull forecasts. "
                     "The darker column is the multiple nearest the one our base price implies. "
                     '<a href="#m-ps" style="font-weight: 600">P/S</a> · <a href="#m-ev" style="font-weight: 600">EV/EBITDA</a> · <a href="#m-pe" style="font-weight: 600">P/E</a> · <a href="#m-fcf" style="font-weight: 600">P/FCF</a>')]
    explain = {"ps": "Price = P/S multiple × FY2027E revenue.",
               "ev": "Price = multiple × FY2027E adjusted EBITDA, less the $2,705,000 of deductions.",
               "pe": "Price = P/E multiple × FY2027E net income, after interest on the existing debt.",
               "fcf": "Price = multiple × FY2027E free cash flow to equity: cash from operations less capex, before debt repayment."}
    for key, mx in M["matrices"].items():
        heads = [f"FY2027E {mx['line'].lower()}"] + [mult(x, 2) for x in mx["mults"]]
        dark = {1 + mx["mults"].index(mx["near"])}
        rows = [(lab_, [money(drv)] + [money(x) for x in vals], {"bold": bold, "dark": {1 + mx['mults'].index(mx['near'])} if lab_ == "Base case" else set()})
                for lab_, drv, bold, vals in mx["rows"]]
        mx_parts += [h3(f"{mx['name']} valuation · FY2027E {mx['line'].lower()}", f"m-{key}"),
                     lead(f"{explain[key]} Our base price implies {mult(mx['implied'], 2)}."),
                     table(heads, rows, est=set(range(1, 6)), dark_cols=dark, min_width=820, first="Row")]
    mx_parts.append(note("Equity multiples (P/S, P/E, P/FCF) give the equity value directly; the projector catch-up and payable deductions are not taken off them. "
                         f"No regional deal discloses these multiples; they are a frame for discussion, not evidence. {WP} › Matrices · {lab('illustrative_assumption')}"))
    out.append(section("mx-h", "Valuation matrices · price in $ (equity value)", "\n".join(mx_parts)))

    d = b["dcf"]
    dcf_rows = [("Adjusted EBITDA", [money(v) for v in F["base"]["Adjusted EBITDA"][1:]] + [""]),
                ("Tax on operating income at 27%", [money(-(F["base"]["Adjusted EBITDA"][i] - F["base"]["Depreciation and amortization"][i]) * m.TAX) for i in (1, 2, 3)] + [""]),
                ("Capex", [money(-v) for v in F["base"]["Capex"][1:]] + [""]),
                ("Unlevered free cash flow · terminal value", [money(v) for v in F["base"]["Unlevered free cash flow"][1:]] + [money(d["tv"])], {"bold": True}),
                ("Discount factor at 14.0%", [f"{x:.4f}" for x in d["factors"]] + [f"{d['factors'][2]:.4f}"]),
                ("Present value", [money(x) for x in d["pv"]] + [money(d["pv_tv"])])]
    grid_g = table([pct(x, d=1) for x in m.GROWTHS], [(pct(r, d=0), [money(x) for x in row], {"dark": {2} if r == m.RATE else set()}) for r, row in zip(m.RATES, M["dcf_growth"])],
                   est=set(range(5)), dark_cols={2}, min_width=620, first="Discount rate \\ terminal growth")
    grid_x = table([mult(x) for x in m.EXIT_MULTIPLES], [(pct(r, d=0), [money(x) for x in row], {"dark": {2} if r == m.RATE else set()}) for r, row in zip(m.RATES, M["dcf_exit"])]
                   + [(f"{m.CASE_NAME[c]} case at 14%", [money(x) for x in M["dcf_exit_by_case"][c]], {"bold": True}) for c in ORDER],
                   est=set(range(5)), dark_cols={2}, min_width=620, first="Discount rate \\ exit multiple")
    out.append(section("dcf-h", "Cash flow value · terminal value by growth in perpetuity or by exit multiple · $", "\n".join([
        lead("Base case, as in v01: FY2027E to FY2029E unlevered free cash flow discounted one to three years at 14.0%, with a terminal value at 1.5% growth."),
        table(["FY2027E", "FY2028E", "FY2029E", "Terminal"], dcf_rows, est={0, 1, 2, 3}, min_width=720),
        note(f"Enterprise value {usd(d['ev'])} recomputed from the whole-dollar cash flows; v01 holds {usd(b['dcf_ev'])}. Terminal value is {pct(d['tv_share'], d=0)} of it. "
             f"Bear {usd(C['bear']['dcf_ev'])}, bull {usd(C['bull']['dcf_ev'])}. 1.5% growth implies an exit at {mult(M['implied_exit'], 2)} FY2029E EBITDA."),
        h3("DCF-only equity value · discount rate and terminal growth"), grid_g,
        h3("DCF-only equity value · discount rate and exit multiple on FY2029E adjusted EBITDA"), grid_x,
        note(f"DCF-only equity value is the DCF enterprise value less $2,705,000 of deductions; it is one third of the price. Darker cells are the settings in the price. {WP} › DCF"),
    ]), link=("#case-base", "Base case statements")))

    cg = table([f"Gift cards {pct(x, d=0)}" for x in m.SHARES],
               [(f"Catch-up {pct(s, d=0)} · {money(s * m.CATCHUP)}", [money(x) for x in row], {"dark": {0} if s == m.CATCHUP_SHARE else set()}) for s, row in zip(m.SHARES, M["catchup_gift"])],
               est=set(range(5)), min_width=760, first="Projector catch-up deducted")
    mc = table([pct(x, d=0) for x in m.SHARES], [(mult(x), [money(v) for v in row], {"dark": {2} if x == m.MULTIPLE else set()}) for x, row in zip(m.EXIT_MULTIPLES, M["mult_catchup"])],
               est=set(range(5)), min_width=620, first="EV/EBITDA \\ catch-up deducted")
    out.append(section("wd-h", "Projector catch-up and gift cards · the cinema write-down · $", "\n".join([
        lead("Two balance-sheet items a buyer pays for after closing: 11 lamp projectors to replace at about $90,000 each (Q-04), and $335,000 of gift cards and memberships owed to patrons (Q-08). "
             "The base price deducts half the projectors and none of the gift cards. Each cell is the base-case equity value."),
        cg, h3("EV/EBITDA multiple and projector catch-up"), mc,
        note(f"Deducting all of both items gives {usd(M['catchup_gift'][4][4])}, " + fixed(f"still {usd(M['catchup_gift'][4][4] - m.OFFER)} above the client's offer.") + " "
             f"Published projector costs run $65,000 to $110,000 (S14). {WP} › Sensitivities · {lab('illustrative_assumption')}"),
    ])))

    af = table([pct(x, d=0) for x in v01.FILM_RENT_COLS],
               [(k if isinstance(k, str) else pct(k, True), [money(x) for x in row], {"bold": isinstance(k, str), "dark": {2} if isinstance(k, str) else set()}) for k, row in v01.ATTENDANCE_FILM.items()],
               est=set(range(5)), min_width=620, first="Attendance growth FY2027E–FY2029E \\ film rental")
    rp = table(["Equity price", "Buyer cash if debt stays", "Buyer cash if debt is repaid at close"],
               [(f"{m.CASE_NAME[c]} case", [money(M['repay'][c][0]), money(M['repay'][c][0]), money(M['repay'][c][1])], {"swatch": c}) for c in ORDER], min_width=620, first="Case")
    out.append(section("sens-h", "Attendance, film rent and debt at closing · $", "\n".join([
        lead("Equity value, base case. The base path is +2.0%, +1.5% and +1.0%; other rows apply one rate to each of FY2027E to FY2029E. From the v01 model run."), af,
        h3("Debt repaid at close or left in place"), rp,
        note(f"Repaying the existing loans at closing adds net debt of {usd(m.NET_DEBT)} to what the buyer funds; the price itself does not change. {WP} › Sensitivities"),
    ])))

    ret_parts = [lead("Bought at Dec 31, 2025 and sold at Dec 31, 2029. Equity in is the price plus $990,000 to replace all 11 projectors and $120,000 to bring film payables back to normal terms. "
                      "Equity out is the exit multiple times FY2029E adjusted EBITDA, less the debt left and plus the cash built. Existing debt stays and is repaid on schedule; no new borrowing, no dividends.")]
    for entry, title in (("offer", fixed(f"At the client's offer of {usd(m.OFFER)}")), ("base", f"At our base price of {usd(b['equity'])}")):
        R = M["returns"][entry]
        rows = [(mult(x), [money(cells[c][0]) for c in ORDER] + [mult(cells[c][1], 2) for c in ORDER] + [pct(cells[c][2]) for c in ORDER],
                 {"dark": {1 + 3 * 0, 4, 7} if x == m.MULTIPLE else set()}) for x, cells in R["rows"]]
        heads = [f"Exit equity {n.lower()}" for n in cols] + [f"Money multiple {n.lower()}" for n in cols] + [f"IRR {n.lower()}" for n in cols]
        ret_parts += [h3(f"{title} · equity in {usd(R['invested'])}"), table(heads, rows, est=set(range(9)), min_width=1000, first="Exit multiple")]
    ret_parts.append(note(f"Darker cells: base case at a 5.0x exit. Returns ignore any saving from the new projectors and any tax on the sale. {WP} › Returns · {lab('illustrative_assumption')}"))
    out.append(section("ret-h", "Buyer returns · four-year hold · $", "\n".join(ret_parts)))

    for c in ORDER:
        x = C[c]
        hd = (f'<div style="display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: baseline"><h2 id="case-{c}-h" style="margin: 0; font-size: 16px; font-weight: 600">'
              f'{m.CASE_NAME[c]} case · FY2026E–FY2029E forecast · $</h2><span style="font-size: 13px; color: #475467">Indicative price <b style="{MONO}; color: #101828">{usd(x["equity"])}</b> · '
              '<a href="#price-h" style="font-weight: 600">Back to price</a></span></div>')
        desc = {"base": "Attendance +4.5% in FY2026E, then +2.0%, +1.5% and +1.0%; film rental 53% of admissions; no buyer savings.",
                "bull": "Attendance +4.0%, +3.0% and +2.0% from FY2027E; film rental 51.5% and concession cost 19% with Buyer Co.'s booking and purchasing.",
                "bear": "Attendance −1.0%, flat, then +0.5% from FY2027E; ticket and concession growth 2.0%; film rental 53.5%."}[c]
        sec = (f'<section id="case-{c}" aria-labelledby="case-{c}-h" style="background: #FFFFFF; border: 1px solid #E3E6EB; border-radius: 10px; padding: 18px; display: flex; flex-direction: column; gap: 10px">\n'
               f"{hd}\n" + lead(desc + " FY2025 is the seller's year, adjusted; shaded columns are estimates. Working capital is held at its Dec 31, 2025 level and no dividends are paid.") + "\n"
               + statement_table(c, M) + "\n" + note(f"Cash flow and balance sheet built by v02 from the v01 forecast; closing cash is within $2 of v01's figure from rounding to whole dollars. {WP} › Statements {m.CASE_NAME[c]}") + "\n</section>")
        out.append(sec)

    att = lambda c, i: pct(g(c, "Attendance", i), True)
    rows = [("Attendance growth FY2026E", [att(c, 0) for c in ORDER]),
            ("Attendance growth FY2027E, FY2028E, FY2029E", [", ".join(att(c, i) for i in (1, 2, 3)) for c in ORDER]),
            ("Ticket price growth from FY2027E", [pct(ticket_g(c, 1), True) for c in ORDER]),
            ("Concession spend growth from FY2027E", [pct(percap_g(c, 1), True) for c in ORDER]),
            ("Film rental % of admissions from FY2027E", [pct(F[c]["Film rental"][1] / F[c]["Admissions revenue"][1]) for c in ORDER]),
            ("Concession cost % of concession sales", [pct(F[c]["Concession cost"][1] / F[c]["Concession revenue"][1], d=2) for c in ORDER]),
            ("Wage inflation", ["3.5%"] * 3), ("Capex, % of revenue", ["3.5%"] * 3), ("Tax rate", ["27.0%"] * 3),
            ("EV/EBITDA multiple, FY2026E", ["5.0x"] * 3), ("Value per screen", ["330,000"] * 3),
            ("Discount rate · terminal growth", ["14.0% · 1.5%"] * 3), ("Projector catch-up deducted", ["50%"] * 3), ("Gift cards deducted", ["0%"] * 3)]
    out.append(section("in-h", "Model inputs by case", table(cols, rows, est={0, 1, 2}, min_width=720, first="Input") + "\n" + note(
        f"Every input is an {lab('illustrative_assumption')}. FY2026E is shared by all cases. {WP} › Assumptions")))

    chk = text_table(["Check", "Result"], [(esc(t), pill("Pass" if p else "FAIL")) for t, p in M["checks"]], min_width=640)
    out.append(section("audit-h", "Model audit checks", chk + "\n" + note(
        f"{sum(p for _, p in M['checks'])} of {len(M['checks'])} pass. The first 26 are v01's; the rest are added by v02. Rounding tolerances come from v01 storing whole dollars. {WP} › Checks")))

    fnd = text_table(["Priority", "Finding", "Detail", "What to do"], [(chip(p, p), f"<b>{esc(h_)}</b>", esc(d_), esc(t_)) for p, h_, d_, t_ in M["findings"]], min_width=900)
    out.append(section("find-h", "Findings and what to change · v02 model review", fnd + "\n" + note("v01's figures are kept as they are, so each finding is shown rather than fixed in the price. The team decides at gate G3.")))

    out.append(section("ref-h", "Workpaper references", refs([
        ("Enterprise value, base case", usd(b["ev"]), ref("v-Weighted enterprise value@1"), "One third each of the DCF, EV/EBITDA and per-screen values."),
        ("Indicative price, base case", usd(b["equity"]), ref("v-Equity value (price)@1"), "Enterprise value less $2,705,000 of deductions."),
        ("DCF enterprise value, base case", usd(b["dcf_ev"]), ref("v-DCF enterprise value@1"), "FY2027E to FY2029E free cash flow at 14.0%, terminal growth 1.5%; worked out on the DCF sheet."),
        ("EV/EBITDA enterprise value", usd(b["eve_ev"]), ref("v-EV / EBITDA enterprise value@1"), "5.0x FY2026E adjusted EBITDA."),
        ("Per-screen enterprise value", usd(b["screen_ev"]), ref("v-Per-screen enterprise value@1"), "$330,000 a screen times 18 screens."),
        ("Base returns at the offer, 5.0x exit", f"{mult(M['returns']['offer']['rows'][2][1]['base'][1], 2)} · {pct(M['returns']['offer']['rows'][2][1]['base'][2])}", ref("ret-offer-5.0"), "Exit equity over equity in, four years."),
    ], NAME)))
    return out


# ---------- Adjustable dashboard ----------

def qa(M):
    """The dashboard's questions and answers, also the number look-up's 'why this value' and the export's Sources sheet:
    (id, category, question, figure, workpaper cell or place, answer). Worked out from the model, so they follow it."""
    C = M["cases"]
    return [
        ("Q-01", "Price", "What is the indicative price?", usd(C['base']['equity']),
         ref("v-Equity value (price)@1"),
         f"The base equity value is {usd(C['base']['equity'])}, the bear case {usd(C['bear']['equity'])} and the bull case {usd(C['bull']['equity'])}. An illustration for coursework, not an opinion of value."),
        ("Q-02", "Client", "How does the client's offer compare?", usd(C['base']['equity'] - m.OFFER),
         ref("v-Our price less client offer@1"),
         f"{usd(m.OFFER)} is {usd(C['base']['equity'] - m.OFFER)} below the base case and {usd(C['bear']['equity'] - m.OFFER)} below the bear case. It sits inside the DCF, EV/EBITDA, per-screen and adviser ranges."),
        ("Q-03", "Price", "How is enterprise value built?", usd(C['base']['ev']),
         ref("v-Weighted enterprise value@1"),
         f"One third each of the DCF ({usd(C['base']['dcf_ev'])}), 5.0x FY2026E adjusted EBITDA ({usd(C['base']['eve_ev'])}) and $330,000 a screen ({usd(C['base']['screen_ev'])})."),
        ("Q-04", "Price", "What comes off to reach equity value?", usd(m.DEDUCTIONS),
         ref("v-Net debt@1"),
         "Net debt of $2,090,000, half of the $990,000 projector catch-up and the $120,000 rise in film rent payable: $2,705,000 in all."),
        ("Q-05", "Sensitivity", "What moves the price most?", "$990,000 swing",
         "Sensitivities",
         "Taken one at a time from the base: projector catch-up deducted 100% to 0% swings $990,000; price per screen $250K to $400K, $900,000; EV/EBITDA 4.0x to 6.0x, $753,490; attendance growth 0% to 3%, $730,554; discount rate 16% to 12%, $628,865; film rent 55% to 51%, $467,804; wage inflation 4.5% to 2.5%, $376,618."),
        ("Q-06", "Multiples", "Why not use Public Circuit A's 10.5x?", "3x to 6x",
         "Comparables screen",
         "It is a listed national chain with scale, a liquid share price and bank access that a three-site independent lacks. The published range for small theaters is 3x to 6x (S5, S18)."),
        ("Q-07", "Profit", "Why is related-party rent adjusted?", "$180,000 a year",
         ref("h-rent@3"),
         "XYZ Realty charges $380,000 at Site 1 against $560,000 at market. Paying for earnings that rest on a discount from the seller's own affiliate would overpay by $180,000 a year of EBITDA, about $900,000 at 5.0x."),
        ("Q-08", "Working capital", "Why are film payables a price issue?", usd(m.WC_ADJ),
         ref("v-Working-capital adjustment@1"),
         "Payables to distributors rose $120,000 in a year. If ABC is paying slowly, cash looks better than it is and the buyer must catch up. The full rise is deducted until an aging shows normal terms."),
        ("Q-09", "Forecast", "Where do buyer savings go?", "Bull case only",
         "Forecast Bull",
         "Only into the bull case. The standalone price leaves them out so the seller is not paid for value the buyer creates."),
        ("Q-10", "Profit", "How reliable is FY2026?", usd(m.FORECAST['base']['Adjusted EBITDA'][0]),
         ref("f-base-Adjusted EBITDA@0"),
         "It is a nine-month management flash with no closed books (Q-12). The EV/EBITDA method applies to FY2026E, so a third of the price depends on it; on FY2025 the same 5.0x gives $1,072,072 less enterprise value."),
        ("Q-11", "Returns", "What would the buyer earn?", pct(M['returns']['offer']['rows'][2][1]['base'][2]),
         ref("ret-offer-5.0"),
         f"Bought at the offer and sold at 5.0x FY2029E EBITDA after four years: {mult(M['returns']['offer']['rows'][2][1]['base'][1], 2)} the money, {pct(M['returns']['offer']['rows'][2][1]['base'][2])} a year in the base case, after paying for all 11 projectors."),
        ("Q-12", "Scenario", "What is real and what is invented?", "Fictional scenario",
         "Sources screen",
         "Invented: the target, its figures, XYZ Realty, Buyer Co., the peers and all people. Real: box office, attendance, wage rates, rents, equipment costs, rules of thumb and the Public Circuit A and B figures, each cited on Sources."),
    ]


INFO = ('<div role="note" style="display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; border-radius: 8px; '
        'background: #E8EEFC; border: 1px solid #B2C5F5; color: #1E40AF">\n<span style="line-height: 1.5"><b>{}</b> {}</span>\n</div>')
INFO_LINK = 'style="font-weight: 600; color: #1E40AF"'


def scenarios_page(M):
    """05 Three scenarios: the fixed cases and the workbook that holds them. The dashboard (06) keeps the inputs."""
    C = M["cases"]
    out = [banner(), header(CRUMB + " / Three scenarios", "Three scenarios", PILLS, button=None)]
    out.append(INFO.format("Three fixed cases to download.",
                           "Bear, base and bull are set in the price workbook and stay the same whatever is typed on the Adjustable dashboard. "
                           "Only the comparison with the client's offer follows the price you type. To test your own assumptions, use the "
                           f'<a href="Dashboard.dc.html" {INFO_LINK}>Adjustable dashboard</a>.'))
    lo, hi = mult(m.EXIT_MULTIPLES[0]), mult(m.EXIT_MULTIPLES[-1])
    holds = text_table(["Model", "What it holds", "Workbook tabs"], [
        ("Case model · bear, base or bull", "One workbook for the case, with formulas. Three statements: income statement, cash flow statement and balance sheet beside the "
                                            "workpaper's own lines. DCF: year by year, with both terminal values. LBO: equity in at closing, equity out at the exit multiple, "
                                            "and the return a year by purchase price and exit multiple. Checks: the model against the workpaper.",
         "Built by the app · Inputs, Three statements, Forecast, Price, DCF, LBO, Checks, Sources"),
        ("Three-statement analysis", "Income statement, cash flow statement and balance sheet for each case, FY2026E to FY2029E, with the forecast lines behind them.",
         "Statements Bear, Statements Base, Statements Bull · Forecast Bear, Forecast Base, Forecast Bull"),
        ("DCF", f"Each case's unlevered free cash flow discounted at {pct(m.RATE)} with terminal growth of {pct(m.GROWTH, d=2)}, worked out year by year, "
                "and the base case across discount rates, growth rates and exit multiples.", "DCF"),
        ("Price by method", "The price for each case from the DCF, EV/EBITDA and per-screen methods less the deductions, with the valuation matrices and the sensitivity tables.",
         "Valuation · Matrices · Sensitivities · Football field"),
        ("LBO · buyer returns", f"What the buyer earns from Dec 31, 2025 to Dec 31, 2029 buying at the client's offer of {fixed(usd(m.OFFER))} or at our base price, with the existing "
                                f"debt staying and no new borrowing: equity at exit, multiple of money and IRR for each case at exit multiples of {lo} to {hi}.", "Returns"),
    ], min_width=760)
    btn = lambda t, c: f'<button type="button" style="min-height: 44px; padding: 0 16px; border-radius: 8px; border: 1px solid {c}; background: {c}; font: inherit; font-weight: 600; color: #FFFFFF">{t}</button>'  # noqa: E731
    cap = 'style="flex: 1 1 320px; min-width: 0; font-size: 12px; color: #475467; line-height: 1.45"'
    models = ('<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">\n'
              + "\n".join(btn(f"Download the {c} case model", "#217346") for c in ORDER)
              + f'\n<span {cap}>One workbook per case · three statements, price, DCF, LBO and checks · formulas throughout</span>\n</div>')
    buttons = ('<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">\n'
               + "\n".join(btn(t, c) for t, c in (("Download the price model", "#217346"), ("Open the price model", "#1D4ED8")))
               + f'\n<span style="flex: 1 1 320px; min-width: 0; font-size: 12px; color: #475467; line-height: 1.45">Three statements, DCF and buyer returns for each case · {NAME}</span>\n</div>')
    out.append(section("dl-h", "Download the three cases · Excel",
                       lead("Each case comes as one Excel model with formulas: the three statements, the price, the DCF and an LBO, built by the app from the price "
                            "workbook's figures. A Checks sheet in each file compares it with the workpaper.")
                       + "\n" + models + "\n" + h3("The workpaper behind them") + "\n"
                       + note("One workbook holds the fixed cases: the three statements, the DCF and the buyer returns for bear, base and bull. It holds values, not "
                              "formulas; each row says what it is, and the Valuation and DCF sheets describe the formulas in words.")
                       + "\n" + buttons + "\n" + h3("What each download holds") + "\n" + holds + "\n"
                       + note("The downloads work in the deployed app. To get the same model for your own assumptions instead of a fixed case, set them on the "
                              '<a href="Dashboard.dc.html" style="font-weight: 600">Adjustable dashboard</a> and download from there.')))

    cols = [m.CASE_NAME[c] for c in ORDER]
    v = lambda key: [money(C[c][key]) for c in ORDER]
    saved = table(cols, [
        ("Equity value", [Cell(money(C[c]["equity"]), {"data-cpk": c}) for c in ORDER], {"bold": True}),
        ("Enterprise value", v("ev")),
        ("EV / FY2025 adjusted EBITDA", [mult(C[c]["ev_x25"]) for c in ORDER]),
        ("EV / FY2026E adjusted EBITDA", [mult(C[c]["ev_x26"]) for c in ORDER]),
        ("Equity less the client's offer", [Cell(money(C[c]["vs_offer"]), {"data-cp": "sgap", "data-of": c}) for c in ORDER]),
        ("DCF equity value", v("dcf_eq")), ("EV/EBITDA equity value", v("eve_eq")), ("Per-screen equity value", v("screen_eq")),
        ("Net debt deducted", [money(m.NET_DEBT)] * 3), ("Projector catch-up deducted", [money(495000)] * 3), ("Working-capital adjustment", [money(m.WC_ADJ)] * 3),
        ("Terminal value share of DCF", [pct(C[c]["dcf"]["tv_share"], d=0) for c in ORDER]),
        ("FY2029E adjusted EBITDA", [money(F[c]["Adjusted EBITDA"][3]) for c in ORDER]),
        ("FY2029E net income", [money(F[c]["Net income"][3]) for c in ORDER]),
        (fixed("IRR at the offer, 5.0x exit"), [pct(M["returns"]["offer"]["rows"][2][1][c][2]) for c in ORDER]),
    ], est={0, 1, 2}, min_width=640, first="Case")
    out.append(section("saved-h", "The three cases · $", lead("The bear, base and bull cases from the model, with the valuation settings at their defaults.")
                       + "\n" + saved + "\n" + note(f"Valuation settings: 5.0x EV/EBITDA, $330,000 per screen, 14.0% discount rate, 1.50% terminal growth, client's offer {cp('price', usd(m.OFFER))}. {WP}"),
                       link=("Model.dc.html", "Open the model")))

    f = F["base"]
    fc = table(m.YEARS, [
        ("Revenue", [money(x) for x in f["Total revenue"]]), ("Adjusted EBITDA", [money(x) for x in f["Adjusted EBITDA"]], {"bold": True}),
        ("Net income", [money(x) for x in f["Net income"]]), ("Unlevered free cash flow", [money(x) for x in f["Unlevered free cash flow"]]),
        ("Debt at year end", [money(x) for x in f["Debt at year end"]]), ("Closing cash", [money(x) for x in C["base"]["cf"]["Closing cash"]]),
    ], est={0, 1, 2, 3}, min_width=640)
    out.append(section("fc-h", "Base-case forecast · $", fc))
    return out


def dashboard_page(M):
    """06 Adjustable dashboard: the deployed app's inputs go in the live slot; the fixed cases are on Three scenarios."""
    out = [banner(), header(CRUMB + " / Adjustable dashboard", "Adjustable dashboard", PILLS, button=None)]
    out.append(INFO.format("Change an assumption and the price updates.",
                           "In the deployed app, the panel below recalculates the price as you type and downloads your case as an Excel model: three statements, DCF and LBO. "
                           f"It compares with the client's offer of {cp('price', usd(m.OFFER))} until you type another. "
                           f'The fixed bear, base and bull cases and their workbook are on <a href="Scenarios.dc.html" {INFO_LINK}>Three scenarios</a>. '
                           "On the design canvas this screen shows only the questions and answers."))
    out.append('<div id="live-slot"></div>')  # the deployed app's adjustable dashboard goes here

    qa_tab = text_table(["ID", "Question", "Answer", "Workpaper cell"], [(i, esc(q), esc(a), f'<span style="{MONO}; font-size: 12px">{esc(c)}</span>')
                                                                      for i, _cat, q, _fig, c, a in qa(M)], min_width=900)
    out.append(section("qa-h", "Questions and answers · how each figure is built", qa_tab + "\n" +note(f"Answers are worked out from the model, so they change when the model changes. Cells are in {NAME}.")))

    levers = [(q[0], esc(q[1]), esc(q[3]), esc(q[4])) for q in QOE if q[0] in ("Q-01", "Q-03", "Q-04", "Q-06", "Q-08", "Q-12", "Q-13")]
    out.append(section("ask-h", "Questions for the seller · levers to add", text_table(["ID", "Question", "Document", "What it moves"], levers, min_width=860) + "\n" + note(
        "Each answer would become a lever on this dashboard. Requests are drafted on the Documents screen and not yet sent."), link=("Documents.dc.html", "Open the request list")))
    return out
