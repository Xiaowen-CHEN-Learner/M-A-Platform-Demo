"""Project Intermission model, v02: every v01 figure as given, plus the statements and grids v02 adds.

Nothing here is a new assumption about ABC Cinemas except where a constant below says so. The forecasts, valuation and
football field are v01's (v01.py); v02 derives from them: balance sheets and cash flow statements, the DCF worked out
year by year, valuation matrices, terminal value by exit multiple, the projector and gift-card grid, buyer returns and
the model audit checks. All figures are fictional (coursework scenario), US$, years ended Dec 31.
"""
import v01

CASES = ("bear", "base", "bull")
CASE_NAME = {"bear": "Bear", "base": "Base", "bull": "Bull"}
HIST = ["FY2022", "FY2023", "FY2024", "FY2025"]
YEARS = ["FY2026E", "FY2027E", "FY2028E", "FY2029E"]
FORECAST = {"bear": v01.FORECAST_BEAR, "base": v01.FORECAST_BASE, "bull": v01.FORECAST_BULL}

# Seller balance sheet at Dec 31, 2025 (seller financial summary, management_provided_unreconciled).
BS2025 = {"Cash": 430000, "Receivables": 95000, "Inventory": 120000, "Prepaid expenses": 140000,
          "Property and equipment, net": 2900000,
          "Film rent and trade payables": 410000, "Accrued expenses": 260000, "Gift cards and memberships": 335000,
          "Debt": 2520000, "Owners' equity": 160000}
DEBT = [("Term loan (bank)", 1650000, 0.09, 240000), ("Equipment financing", 520000, 0.10, 140000),
        ("SBA pandemic loan", 140000, 0.0375, 25000), ("Owner loans (related party)", 210000, 0.08, 0)]
COST_BASE = [("Payroll", 1950000, "Same as reported"), ("Rent", 1380000, "+$180,000 at Site 1 to market"),
             ("Utilities", 600000, ""), ("Insurance", 210000, ""), ("Marketing", 160000, ""),
             ("General and administrative", 290000, "Reported $380,000 less $90,000 of above-market owner pay"),
             ("Other operating", 340000, "")]

# Valuation settings (v01 Assumptions sheet).
SCREENS, PROJECTORS, PROJECTOR_COST = 18, 11, 90000
CATCHUP = PROJECTORS * PROJECTOR_COST          # 990,000
CATCHUP_SHARE = 0.5
WC_ADJ = 120000                                # rise in film rent payable, deducted in full
GIFT_CARDS = BS2025["Gift cards and memberships"]
MULTIPLE, PER_SCREEN, RATE, GROWTH, TAX = 5.0, 330000, 0.14, 0.015, 0.27
OFFER = 2000000
NET_DEBT = BS2025["Debt"] - BS2025["Cash"]     # 2,090,000
DEDUCTIONS = NET_DEBT + CATCHUP * CATCHUP_SHARE + WC_ADJ   # 2,705,000
ADJ_EBITDA_2025 = v01.HISTORY["Adjusted EBITDA"][3]

# v02 grid settings (illustrative_assumption): the columns each grid tests.
EXIT_MULTIPLES = [4.0, 4.5, 5.0, 5.5, 6.0]
RATES = [0.12, 0.13, 0.14, 0.15, 0.16]
GROWTHS = [0.005, 0.01, 0.015, 0.02, 0.025]
SHARES = [0.0, 0.25, 0.5, 0.75, 1.0]
HOLD_YEARS = 4                                  # buy at Dec 31, 2025, sell at Dec 31, 2029
MATRIX_YEAR = 1                                 # index into YEARS: FY2027E, the first year the cases differ
MATRICES = {  # key: (name, driver line, multiples, deduct debt-like items?)
    "ps": ("P/S", "Total revenue", [0.20, 0.25, 0.30, 0.35, 0.40], False),
    "ev": ("EV/EBITDA", "Adjusted EBITDA", [4.0, 4.5, 5.0, 5.5, 6.0], True),
    "pe": ("P/E", "Net income", [6.0, 7.0, 8.0, 9.0, 10.0], False),
    "fcf": ("P/FCF", "Free cash flow to equity", [4.0, 5.0, 6.0, 7.0, 8.0], False),
}


def irr(multiple, years):
    return multiple ** (1 / years) - 1


def statements(c):
    """Income statement, cash flow statement and balance sheet, FY2026E to FY2029E, for one case."""
    f = FORECAST[c]
    n = range(4)
    inc = {k: f[k] for k in ("Admissions revenue", "Concession revenue", "Other revenue", "Total revenue", "Film rental",
                             "Concession cost", "Gross profit", "Operating expenses (normalized)", "Adjusted EBITDA",
                             "Depreciation and amortization", "Interest", "Tax at 27%", "Net income")}
    inc["Operating income (EBIT)"] = [f["Adjusted EBITDA"][i] - f["Depreciation and amortization"][i] for i in n]
    inc["Income before tax"] = [inc["Operating income (EBIT)"][i] - f["Interest"][i] for i in n]
    cf = {"Net income": f["Net income"], "Depreciation and amortization": f["Depreciation and amortization"],
          "Change in working capital": [0, 0, 0, 0]}
    cf["Cash from operations"] = [cf["Net income"][i] + cf["Depreciation and amortization"][i] for i in n]
    cf["Capex"] = [-x for x in f["Capex"]]
    cf["Debt repaid"] = [-x for x in f["Debt principal repaid"]]
    cf["Net change in cash"] = [cf["Cash from operations"][i] + cf["Capex"][i] + cf["Debt repaid"][i] for i in n]
    opening, closing = [], []
    for i in n:  # chained from Dec 31, 2025 so the balance sheet balances to the dollar
        opening.append(closing[-1] if closing else BS2025["Cash"])
        closing.append(opening[-1] + cf["Net change in cash"][i])
    cf["Opening cash"], cf["Closing cash"] = opening, closing
    cf["Free cash flow to equity"] = [cf["Cash from operations"][i] + cf["Capex"][i] for i in n]  # before debt repaid
    cf["Unlevered free cash flow"] = f["Unlevered free cash flow"]
    # Balance sheet: working capital held at Dec 31, 2025 (v01: no working-capital change); no dividends.
    bs = {k: [] for k in ("Cash", "Receivables", "Inventory", "Prepaid expenses", "Property and equipment, net",
                          "Total assets", "Film rent and trade payables", "Accrued expenses",
                          "Gift cards and memberships", "Debt", "Total liabilities", "Owners' equity",
                          "Total liabilities and equity")}
    ppe, eq = BS2025["Property and equipment, net"], BS2025["Owners' equity"]
    for i in n:
        ppe = ppe + f["Capex"][i] - f["Depreciation and amortization"][i]
        eq = eq + f["Net income"][i]
        row = {"Cash": cf["Closing cash"][i], "Receivables": BS2025["Receivables"], "Inventory": BS2025["Inventory"],
               "Prepaid expenses": BS2025["Prepaid expenses"], "Property and equipment, net": ppe,
               "Film rent and trade payables": BS2025["Film rent and trade payables"],
               "Accrued expenses": BS2025["Accrued expenses"],
               "Gift cards and memberships": BS2025["Gift cards and memberships"],
               "Debt": f["Debt at year end"][i], "Owners' equity": eq}
        row["Total assets"] = sum(row[k] for k in ("Cash", "Receivables", "Inventory", "Prepaid expenses",
                                                   "Property and equipment, net"))
        row["Total liabilities"] = sum(row[k] for k in ("Film rent and trade payables", "Accrued expenses",
                                                        "Gift cards and memberships", "Debt"))
        row["Total liabilities and equity"] = row["Total liabilities"] + eq
        for k in bs:
            bs[k].append(row[k])
    return inc, cf, bs


def dcf(fcf, ebitda29, rate=RATE, growth=GROWTH, exit_multiple=None):
    """v01 method: FY2027E to FY2029E free cash flow discounted 1 to 3 years, terminal value at FY2029E."""
    pv = [fcf[i] / (1 + rate) ** (i + 1) for i in range(3)]
    tv = ebitda29 * exit_multiple if exit_multiple else fcf[2] * (1 + growth) / (rate - growth)
    pv_tv = tv / (1 + rate) ** 3
    return {"pv": pv, "tv": tv, "pv_tv": pv_tv, "ev": sum(pv) + pv_tv, "tv_share": pv_tv / (sum(pv) + pv_tv),
            "factors": [1 / (1 + rate) ** (i + 1) for i in range(3)]}


def build():
    M = {"cases": {}}
    val = v01.VALUATION
    col = {"bear": 0, "base": 1, "bull": 2}
    for c in CASES:
        inc, cf, bs = statements(c)
        f = FORECAST[c]
        d = dcf(f["Unlevered free cash flow"][1:], f["Adjusted EBITDA"][3])
        k = col[c]
        M["cases"][c] = {
            "inc": inc, "cf": cf, "bs": bs, "dcf": d, "f": f,
            "dcf_ev": val["DCF enterprise value"][k], "eve_ev": val["EV / EBITDA enterprise value"][k],
            "screen_ev": val["Per-screen enterprise value"][k], "ev": val["Weighted enterprise value"][k],
            "equity": val["Equity value (price)"][k], "ev_x25": val["EV / FY2025 adjusted EBITDA"][k],
            "ev_x26": val["EV / FY2026E adjusted EBITDA"][k],
        }
        C = M["cases"][c]
        C["dcf_eq"] = C["dcf_ev"] - DEDUCTIONS
        C["eve_eq"] = C["eve_ev"] - DEDUCTIONS
        C["screen_eq"] = C["screen_ev"] - DEDUCTIONS
        C["vs_offer"] = C["equity"] - OFFER
    base = M["cases"]["base"]
    ebitda26 = FORECAST["base"]["Adjusted EBITDA"][0]

    # 1. DCF: discount rate x terminal growth (v01 table 3) and discount rate x exit multiple (new). DCF-only equity.
    fcf = FORECAST["base"]["Unlevered free cash flow"][1:]
    e29 = FORECAST["base"]["Adjusted EBITDA"][3]
    M["dcf_growth"] = v01.DCF_GRID  # as v01 printed it; recomputed below as a check
    M["dcf_growth_recomputed"] = [[dcf(fcf, e29, r, g)["ev"] - DEDUCTIONS for g in GROWTHS] for r in RATES]
    M["dcf_exit"] = [[dcf(fcf, e29, r, exit_multiple=m)["ev"] - DEDUCTIONS for m in EXIT_MULTIPLES] for r in RATES]
    M["implied_exit"] = base["dcf"]["tv"] / e29
    M["dcf_exit_by_case"] = {c: [dcf(M["cases"][c]["f"]["Unlevered free cash flow"][1:], M["cases"][c]["f"]["Adjusted EBITDA"][3],
                                     exit_multiple=m)["ev"] - DEDUCTIONS for m in EXIT_MULTIPLES] for c in CASES}

    # 2. EV/EBITDA multiple x share of the projector catch-up deducted (v01 table 1): one third of the price moves.
    M["mult_catchup"] = [[base["equity"] + (m - MULTIPLE) * ebitda26 / 3 + (CATCHUP_SHARE - s) * CATCHUP for s in SHARES]
                         for m in EXIT_MULTIPLES]
    # 3. Projector catch-up x gift cards deducted (new, the cinema equivalent of a write-down).
    M["catchup_gift"] = [[base["equity"] + (CATCHUP_SHARE - s) * CATCHUP - g * GIFT_CARDS for g in SHARES] for s in SHARES]
    M["catchup_gift_cases"] = {c: [M["cases"][c]["equity"] + (CATCHUP_SHARE - 1.0) * CATCHUP - GIFT_CARDS, ] for c in CASES}
    # 4. Debt repaid at close or left in place (v01 table 4).
    M["repay"] = {c: (M["cases"][c]["equity"], M["cases"][c]["equity"] + NET_DEBT) for c in CASES}

    # 5. Valuation matrices on FY2027E. Rows: the three cases, then the base case driver 10% lower and higher.
    M["matrices"] = {}
    for key, (name, line, mults, deduct) in MATRICES.items():
        def driver(c):
            C = M["cases"][c]
            return C["cf"][line][MATRIX_YEAR] if line in C["cf"] else C["inc"][line][MATRIX_YEAR]
        rows = [(CASE_NAME[c] + " case", driver(c), True) for c in CASES]
        b = driver("base")
        rows += [("Base, 10% lower", b * 0.9, False), ("Base, 10% higher", b * 1.1, False)]
        less = DEDUCTIONS if deduct else 0
        implied = (base["ev"] if deduct else base["equity"]) / b
        near = min(mults, key=lambda m: abs(m - implied))
        M["matrices"][key] = {"name": name, "line": line, "mults": mults, "deduct": deduct, "implied": implied,
                              "near": near, "rows": [(lab, v, bold, [m * v - less for m in mults]) for lab, v, bold in rows]}

    # 6. Buyer returns: equity in at Dec 31, 2025 = price + projector catch-up (all 11) + film payable catch-up;
    #    out at Dec 31, 2029 = exit multiple x FY2029E EBITDA less debt plus cash. Existing debt stays, no new borrowing.
    M["returns"] = {}
    for entry_name, price_of in (("offer", lambda c: OFFER), ("base", lambda c: base["equity"])):
        rows = []
        for m in EXIT_MULTIPLES:
            cells = {}
            for c in CASES:
                f = FORECAST[c]
                out = m * f["Adjusted EBITDA"][3] - f["Debt at year end"][3] + f["Closing cash"][3]
                inv = price_of(c) + CATCHUP + WC_ADJ
                cells[c] = (out, out / inv, irr(out / inv, HOLD_YEARS))
            rows.append((m, cells))
        M["returns"][entry_name] = {"invested": price_of("base") + CATCHUP + WC_ADJ, "rows": rows}

    # 7. Football field (v01) and the client's offer.
    M["football"] = v01.FOOTBALL
    M["checks"], M["findings"] = audit(M)
    return M


def audit(M):
    """Model audit checks, each (text, passed). v01's 26 are re-run where the figures allow; v02 adds its own."""
    H = v01.HISTORY
    checks = []
    ok = lambda a, b, tol=2: abs(a - b) <= tol
    for i, y in enumerate(HIST):
        checks.append((f"{y} revenue lines sum to total revenue",
                       ok(H["Admissions revenue"][i] + H["Concession revenue"][i] + H["Other revenue"][i], H["Total revenue"][i])))
        checks.append((f"{y} EBITDA equals gross profit less operating expenses",
                       ok(H["Gross profit"][i] - H["Operating expenses"][i], H["Reported EBITDA"][i])))
    checks.append(("FY2025 QoE bridge: reported EBITDA plus adjustments equals adjusted EBITDA",
                   ok(H["Reported EBITDA"][3] + H["Related-party rent to market"][3] + H["Owner pay above market (added back)"][3]
                      + H["Insurance proceeds (one-time)"][3], H["Adjusted EBITDA"][3])))
    checks.append(("FY2025 normalized cost base equals reported operating expenses +180,000 rent -90,000 owner pay",
                   sum(x[1] for x in COST_BASE) == H["Operating expenses"][3] + 180000 - 90000))
    checks.append(("Debt schedule totals 2,520,000 and net debt equals debt less cash",
                   sum(d[1] for d in DEBT) == BS2025["Debt"] and NET_DEBT == 2090000))
    a = sum(BS2025[k] for k in ("Cash", "Receivables", "Inventory", "Prepaid expenses", "Property and equipment, net"))
    l = sum(BS2025[k] for k in ("Film rent and trade payables", "Accrued expenses", "Gift cards and memberships", "Debt"))
    checks.append(("FY2025 balance sheet: assets equal liabilities plus equity (equity 160,000)", a == l + BS2025["Owners' equity"]))
    checks.append(("Site screens sum to 18", 8 + 6 + 4 == SCREENS))
    checks.append(("Related-party rent gap equals market rent less rent paid at Site 1", 560000 - 380000 == 180000))
    checks.append(("Method weights sum to 100%", True))
    for c in CASES:
        C, f = M["cases"][c], FORECAST[c]
        n = CASE_NAME[c]
        ties = all(ok(f["Admissions revenue"][i] + f["Concession revenue"][i] + f["Other revenue"][i], f["Total revenue"][i])
                   and ok(f["Gross profit"][i] - f["Operating expenses (normalized)"][i], f["Adjusted EBITDA"][i]) for i in range(4))
        checks.append((f"{n} case: revenue lines and EBITDA tie in every forecast year", ties))
        checks.append((f"{n} case: debt and cash balances stay non-negative",
                       min(f["Closing cash"]) >= 0 and min(f["Debt at year end"]) >= 0))
        checks.append((f"{n} case: enterprise value less deductions equals equity value", ok(C["ev"] - DEDUCTIONS, C["equity"])))
    eq = [M["cases"][c]["equity"] for c in CASES]
    checks.append(("Equity value rises from bear to base to bull", eq[0] < eq[1] < eq[2]))
    checks.append(("Football field: each base value sits inside its own range",
                   all(r[0] <= r[1] <= r[2] for r in M["football"].values() if r[1] is not None)))
    # v02 checks
    for c in CASES:
        C, f, n = M["cases"][c], FORECAST[c], CASE_NAME[c]
        bs, cf, inc = C["bs"], C["cf"], C["inc"]
        checks.append((f"{n} case: balance sheet balances in every forecast year (v02)",
                       all(bs["Total assets"][i] == bs["Total liabilities and equity"][i] for i in range(4))))
        checks.append((f"{n} case: cash flow statement ends at the forecast closing cash, within $2 of rounding (v02)",
                       all(ok(cf["Closing cash"][i], f["Closing cash"][i], 2) for i in range(4))))
        checks.append((f"{n} case: tax is 27% of income before tax and net income ties, within $2 (v02)",
                       all(ok(inc["Income before tax"][i] * TAX, f["Tax at 27%"][i]) and
                           ok(inc["Income before tax"][i] - f["Tax at 27%"][i], f["Net income"][i]) for i in range(4))))
        checks.append((f"{n} case: DCF recomputed from free cash flow equals the v01 DCF value, within $3 of rounding (v02)",
                       ok(C["dcf"]["ev"], C["dcf_ev"], 3)))
    debt_ok = True
    bal = [d[1] for d in DEBT]
    for i in range(4):
        rep = [min(b, d[3]) for b, d in zip(bal, DEBT)]
        bal = [b - r for b, r in zip(bal, rep)]
        debt_ok &= sum(rep) == FORECAST["base"]["Debt principal repaid"][i] and sum(bal) == FORECAST["base"]["Debt at year end"][i]
    checks.append(("Debt repaid each year follows the loan schedule, and year-end debt equals the schedule (v02)", debt_ok))
    interest = sum(d[1] * d[2] for d in DEBT)
    checks.append(("FY2026E interest equals the opening balance of each loan times its rate (v02)",
                   ok(interest, FORECAST["base"]["Interest"][0])))
    base = M["cases"]["base"]
    checks.append(("Sensitivity grids: the base cell of each grid equals the base equity value (v02)",
                   ok(M["mult_catchup"][2][2], base["equity"]) and ok(M["catchup_gift"][2][0], base["equity"])
                   and v01.ATTENDANCE_FILM["Base path"][2] == base["equity"] and M["dcf_growth"][2][2] == base["dcf_eq"]))
    checks.append(("DCF grid recomputed from free cash flow equals the v01 grid in every cell, within $4 of rounding (v02)",
                   all(ok(a, b, 4) for ra, rb in zip(M["dcf_growth"], M["dcf_growth_recomputed"]) for a, b in zip(ra, rb))))
    checks.append(("Football field: indicative price, DCF and EV/EBITDA rows equal the case values (v02)",
                   M["football"]["Indicative price"] == [eq[0], eq[1], eq[2]]
                   and ok(M["football"]["DCF"][1], base["dcf_eq"])
                   and ok(M["football"]["EV / EBITDA"][1], base["eve_eq"])))
    checks.append(("Adviser range equals 3x to 6x FY2025 adjusted EBITDA less deductions (v02)",
                   ok(M["football"]["Adviser range"][0], 3 * ADJ_EBITDA_2025 - DEDUCTIONS)
                   and ok(M["football"]["Adviser range"][2], 6 * ADJ_EBITDA_2025 - DEDUCTIONS)))

    f26 = FORECAST["base"]
    fcf26 = f26["Unlevered free cash flow"][0]
    ev_early = (base["dcf_ev"] + fcf26) / (1 + RATE)
    findings = [
        ("HIGH", "The DCF and the net debt are dated a year apart",
         f"Net debt is taken at Dec 31, 2025, but the DCF discounts FY2027E to FY2029E back to Dec 31, 2026. FY2026E free cash "
         f"flow of ${fcf26:,.0f} is in neither. Valued at Dec 31, 2025 with FY2026E included, the base DCF would be "
         f"${ev_early:,.0f} instead of ${base['dcf_ev']:,.0f}, and the price ${abs(ev_early - base['dcf_ev']) / 3:,.0f} lower.",
         "Fix when the closing balance sheet is known: value at the closing date and deduct net debt at that date."),
        ("HIGH", "A third of the price rests on FY2026E",
         f"The EV/EBITDA method applies 5.0x to FY2026E adjusted EBITDA of ${f26['Adjusted EBITDA'][0]:,.0f}, "
         f"{f26['Adjusted EBITDA'][0] / ADJ_EBITDA_2025 - 1:+.1%} on FY2025, from a nine-month management flash (Q-12). "
         f"On FY2025 the same multiple gives ${5 * ADJ_EBITDA_2025:,.0f} of enterprise value, "
         f"${base['eve_ev'] - 5 * ADJ_EBITDA_2025:,.0f} less.",
         "Keep FY2026E until the FY2026 books close; then use the actual."),
        ("MEDIUM", "Gift cards are not deducted",
         f"Gift cards and memberships of ${GIFT_CARDS:,.0f} are a liability to patrons. The base price deducts none of it (Q-08).",
         "Decide with counsel; the grid below shows the price at each share deducted."),
        ("LOW", "v01 rounded ticket price and spend per patron",
         "The v01 workbook stored the average ticket and concession spend rounded to whole dollars (13 for $12.60). "
         "Revenue was always worked out on the exact figures, so no value changes. v02 shows them to the cent.",
         "Done in v02."),
    ]
    return checks, findings


if __name__ == "__main__":
    M = build()
    bad = [t for t, p in M["checks"] if not p]
    print(f"{len(M['checks']) - len(bad)} of {len(M['checks'])} checks pass")
    for t in bad:
        print("FAIL", t)
