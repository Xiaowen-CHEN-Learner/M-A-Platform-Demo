"""Write MNA_Data_ProjectIntermission_PriceScenarios_v02.xlsx: values only, every figure on the Intermission money pages.

Each row is labelled in column A; a row can carry a key so the screens can name the cell it sits in (REF[key]).
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

import model as m
import v01

NAME = "MNA_Data_ProjectIntermission_PriceScenarios_v02"
REF = {}  # key -> "Sheet › B12"
BOLD = Font(bold=True)
HEAD = PatternFill("solid", fgColor="EEF0F3")
EST = PatternFill("solid", fgColor="FFF4E5")
MONEY, PCT, MULT, CENTS = '#,##0;(#,##0)', '0.0%;-0.0%', '0.00"x"', '#,##0.00'


class Sheet:
    def __init__(self, ws):
        self.ws, self.r = ws, 0

    def head(self, *cells, est_from=None):
        self.r += 1
        for i, v in enumerate(cells):
            c = self.ws.cell(self.r, i + 1, v)
            c.font, c.fill = BOLD, (EST if est_from is not None and i >= est_from else HEAD)
        return self

    def title(self, text):
        self.r += 2 if self.r else 1
        self.ws.cell(self.r, 1, text).font = Font(bold=True, size=12)
        return self

    def row(self, label, values, fmt=MONEY, key=None, bold=False, note=None):
        self.r += 1
        self.ws.cell(self.r, 1, label).font = BOLD if bold else Font()
        for i, v in enumerate(values):
            c = self.ws.cell(self.r, i + 2, None if v is None else (round(v) if fmt == MONEY and isinstance(v, float) else v))
            c.number_format = fmt
            if bold:
                c.font = BOLD
        if note:
            self.ws.cell(self.r, len(values) + 2, note)
        if key:
            REF[key] = f"{self.ws.title} › B{self.r}"
            for i in range(len(values)):
                REF[f"{key}@{i}"] = f"{self.ws.title} › {get_column_letter(i + 2)}{self.r}"
        return self

    def text(self, label, value):
        self.r += 1
        self.ws.cell(self.r, 1, label).font = BOLD
        self.ws.cell(self.r, 2, value).alignment = Alignment(wrap_text=False)
        return self

    def widths(self, first=58, rest=15, n=12):
        self.ws.column_dimensions["A"].width = first
        for i in range(2, n + 2):
            self.ws.column_dimensions[get_column_letter(i)].width = rest
        return self


def unit(rev, att):
    return [r / a for r, a in zip(rev, att)]


def write(M, path):
    wb = Workbook()
    wb.remove(wb.active)
    S = lambda name: Sheet(wb.create_sheet(name))

    s = S("Read me").widths(26, 110, 1)
    s.title("Project Intermission: price scenarios workbook, v02")
    s.text("Scenario", "Fictional scenario for coursework. ABC Cinemas, XYZ Realty, Buyer Co., the owners and every seller figure are invented. Market data is cited on the Sources screen of the app.")
    s.text("Workpaper name", NAME)
    s.text("Units", "US dollars, whole dollars, fiscal years ended Dec 31. Shaded columns are estimates.")
    s.text("What v02 keeps", "Every v01 figure, unchanged: history, the three forecasts, the valuation, the football field and the v01 sensitivity tables.")
    s.text("What v02 adds", "Balance sheets and cash flow statements for each case; the DCF worked out year by year; terminal value by exit multiple; valuation matrices (P/S, EV/EBITDA, P/E, P/FCF); projector catch-up and gift-card grid; buyer returns; model audit checks and findings.")
    s.text("Correction", "v01 stored the average ticket and concession spend per patron rounded to whole dollars. v02 shows them to the cent. No value changes.")
    s.text("How it is built", "Values only, written by projects/intermission/build/make.py in the app repository from the v01 figures. Each row says what it is; formulas are described in words on the Valuation and DCF sheets.")
    s.text("Evidence label", "fictional_scenario for all seller figures; illustrative_assumption for forecast and valuation inputs.")
    s.text("Team", "Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp, An Pham")

    s = S("Assumptions").widths(62, 16, 3).head("Assumption", "Bear", "Base", "Bull")
    f = m.FORECAST
    g = lambda c, line, i, j: f[c][line][i] / f[c][line][j] - 1
    att0 = v01.HISTORY["Attendance"][3]
    for i, y in enumerate(m.YEARS):
        s.row(f"Attendance growth {y}", [f[c]["Attendance"][i] / (f[c]["Attendance"][i - 1] if i else att0) - 1 for c in m.CASES], PCT, key=f"as-att{i}")
    for i, y in enumerate(m.YEARS[1:], 1):
        s.row(f"Ticket price growth {y}", [unit(f[c]["Admissions revenue"], f[c]["Attendance"])[i] / unit(f[c]["Admissions revenue"], f[c]["Attendance"])[i - 1] - 1 for c in m.CASES], PCT)
    for i, y in enumerate(m.YEARS[1:], 1):
        s.row(f"Film rental % of admissions {y}", [f[c]["Film rental"][i] / f[c]["Admissions revenue"][i] for c in m.CASES], PCT, key=f"as-film{i}")
    for i, y in enumerate(m.YEARS[1:], 1):
        s.row(f"Concession cost % of concession revenue {y}", [f[c]["Concession cost"][i] / f[c]["Concession revenue"][i] for c in m.CASES], PCT)
    for label, v, fmt in (("Wage inflation", 0.035, PCT), ("EV / EBITDA multiple on FY2026E adjusted EBITDA", m.MULTIPLE, MULT),
                          ("Value per screen", m.PER_SCREEN, MONEY), ("Discount rate", m.RATE, PCT), ("Terminal growth", m.GROWTH, '0.00%'),
                          ("Catch-up capex deducted (share of 990,000)", m.CATCHUP_SHARE, PCT), ("Working-capital adjustment", m.WC_ADJ, MONEY),
                          ("Gift cards deducted (share of 335,000)", 0.0, PCT), ("Cash tax rate", m.TAX, PCT),
                          ("Maintenance capex (% of revenue)", 0.035, PCT), ("Client's offer (equity value)", m.OFFER, MONEY)):
        s.row(label, [v] * 3, fmt)
    s.row("Weights: DCF / EV-EBITDA / per screen", ["1/3 each"] * 3, "@")
    s.row("Transaction fees (% of EV)", [0.0] * 3, PCT)

    s = S("History").widths().head("Line", *m.HIST)
    H = v01.HISTORY
    s.row("Attendance", H["Attendance"], '#,##0', key="h-att")
    s.row("Average ticket price", unit(H["Admissions revenue"], H["Attendance"]), CENTS, key="h-tix")
    s.row("Concession per patron", unit(H["Concession revenue"], H["Attendance"]), CENTS, key="h-percap")
    for k in ("Admissions revenue", "Concession revenue", "Other revenue"):
        s.row(k, H[k])
    s.row("Total revenue", H["Total revenue"], key="h-rev", bold=True)
    s.row("Revenue growth", [None] + [H["Total revenue"][i] / H["Total revenue"][i - 1] - 1 for i in (1, 2, 3)], PCT)
    for k in ("Film rental", "Concession cost", "Gross profit", "Operating expenses"):
        s.row(k, H[k], key="h-" + k.split()[0].lower())
    s.row("Reported EBITDA", H["Reported EBITDA"], key="h-rep", bold=True)
    s.row("Reported EBITDA margin", [a / b for a, b in zip(H["Reported EBITDA"], H["Total revenue"])], PCT)
    s.row("Related-party rent to market", H["Related-party rent to market"], key="h-rent")
    s.row("Owner pay above market (added back)", H["Owner pay above market (added back)"], key="h-owner")
    s.row("Insurance proceeds (one-time)", H["Insurance proceeds (one-time)"], key="h-ins")
    s.row("Adjusted EBITDA", H["Adjusted EBITDA"], key="h-adj", bold=True)
    s.row("Adjusted EBITDA margin", [a / b for a, b in zip(H["Adjusted EBITDA"], H["Total revenue"])], PCT, key="h-adjm")
    s.row("Film rental % of admissions", [a / b for a, b in zip(H["Film rental"], H["Admissions revenue"])], PCT)
    s.row("Concession cost % of concession revenue", [a / b for a, b in zip(H["Concession cost"], H["Concession revenue"])], PCT)

    s = S("Seller balance sheet").widths(46, 16, 4)
    s.title("Balance sheet at Dec 31, 2025").head("Line", "Amount")
    for k, v in m.BS2025.items():
        s.row(k, [v], key="bs25-" + k.split()[0].lower())
    s.row("Net debt (debt less cash)", [m.NET_DEBT], key="nd", bold=True)
    s.title("Debt at Dec 31, 2025").head("Loan", "Balance", "Rate", "Annual repayment")
    for name, bal, rate, rep in m.DEBT:
        s.r += 1
        for i, (v, fmt) in enumerate(((name, None), (bal, MONEY), (rate, '0.00%'), (rep, MONEY))):
            c = s.ws.cell(s.r, i + 1, v)
            if fmt:
                c.number_format = fmt
    s.row("Gross debt", [sum(d[1] for d in m.DEBT)], bold=True)
    s.title("FY2025 normalized cost base").head("Line", "Amount", "Change from reported")
    for name, v, note in m.COST_BASE:
        s.row(name, [v], note=note)
    s.row("Total", [sum(x[1] for x in m.COST_BASE)], bold=True, key="costbase")

    for c in m.CASES:
        C = M["cases"][c]
        s = S(f"Forecast {m.CASE_NAME[c]}").widths().head("Line", *m.YEARS, est_from=1)
        F = C["f"]
        s.row("Attendance", F["Attendance"], '#,##0')
        s.row("Average ticket price", unit(F["Admissions revenue"], F["Attendance"]), CENTS)
        s.row("Concession per patron", unit(F["Concession revenue"], F["Attendance"]), CENTS)
        for k in ("Admissions revenue", "Concession revenue", "Other revenue", "Total revenue", "Film rental", "Concession cost",
                  "Gross profit", "Operating expenses (normalized)", "Adjusted EBITDA", "Depreciation and amortization",
                  "Interest", "Tax at 27%", "Net income", "Capex", "Debt principal repaid", "Closing cash", "Debt at year end",
                  "Unlevered free cash flow"):
            s.row(k, F[k], key=f"f-{c}-{k}", bold=k in ("Total revenue", "Adjusted EBITDA", "Net income"))

    for c in m.CASES:
        C = M["cases"][c]
        s = S(f"Statements {m.CASE_NAME[c]}").widths().title(f"{m.CASE_NAME[c]} case: income statement").head("Line", *m.YEARS, est_from=1)
        inc, cf, bs = C["inc"], C["cf"], C["bs"]
        for k in ("Total revenue", "Film rental", "Concession cost", "Gross profit", "Operating expenses (normalized)",
                  "Adjusted EBITDA", "Depreciation and amortization", "Operating income (EBIT)", "Interest", "Income before tax",
                  "Tax at 27%", "Net income"):
            sign = -1 if k in ("Film rental", "Concession cost", "Operating expenses (normalized)", "Depreciation and amortization", "Interest", "Tax at 27%") else 1
            s.row(k, [sign * v for v in inc[k]], key=f"is-{c}-{k}", bold=k in ("Gross profit", "Adjusted EBITDA", "Net income"))
        s.title(f"{m.CASE_NAME[c]} case: cash flow statement").head("Line", *m.YEARS, est_from=1)
        for k in ("Net income", "Depreciation and amortization", "Change in working capital", "Cash from operations", "Capex",
                  "Debt repaid", "Net change in cash", "Opening cash", "Closing cash", "Free cash flow to equity", "Unlevered free cash flow"):
            s.row(k, cf[k], key=f"cf-{c}-{k}", bold=k in ("Cash from operations", "Net change in cash", "Closing cash"))
        s.title(f"{m.CASE_NAME[c]} case: balance sheet at Dec 31").head("Line", "FY2025", *m.YEARS, est_from=2)
        for k in bs:
            first = m.BS2025.get(k, {"Total assets": 3685000, "Total liabilities": 3525000, "Total liabilities and equity": 3685000}.get(k))
            s.row(k, [first] + bs[k], key=f"bs-{c}-{k}", bold=k.startswith("Total"))
        s.row("Assets less liabilities and equity", [0] + [a - b for a, b in zip(bs["Total assets"], bs["Total liabilities and equity"])])

    s = S("Valuation").widths(44, 16, 4).head("Line", "Bear", "Base", "Bull", "How it is worked out")
    words = {"FY2026E adjusted EBITDA": "Forecast sheet, FY2026E column", "DCF enterprise value": "Present value of FY2027E to FY2029E free cash flow plus the discounted terminal value (DCF sheet)",
             "EV / EBITDA enterprise value": "5.0x FY2026E adjusted EBITDA", "Per-screen enterprise value": "$330,000 x 18 screens",
             "Weighted enterprise value": "One third each of the three methods", "Net debt": "Debt 2,520,000 less cash 430,000",
             "Catch-up capex deducted": "Half of 11 projectors x 90,000", "Working-capital adjustment": "Rise in film rent payable, 290,000 to 410,000",
             "Equity value (price)": "Enterprise value less the three deductions", "Buyer equity required": "Equity value; no fees, no new borrowing",
             "Client's offer": "Buyer Co. indication for 100% of the equity", "Our price less client offer": "Equity value less offer",
             "EV / FY2025 adjusted EBITDA": "Enterprise value / 915,820", "EV / FY2026E adjusted EBITDA": "Enterprise value / FY2026E adjusted EBITDA"}
    for k, v in v01.VALUATION.items():
        s.row(k, v, MULT if k.startswith("EV /") and "enterprise value" not in k else MONEY, key="v-" + k, note=words.get(k), bold=k in ("Weighted enterprise value", "Equity value (price)"))
    for k, lab in (("dcf_eq", "DCF equity value"), ("eve_eq", "EV / EBITDA equity value"), ("screen_eq", "Per-screen equity value")):
        s.row(lab, [M["cases"][c][k] for c in m.CASES], key="v-" + lab, note="Enterprise value less 2,705,000 of deductions")

    s = S("DCF").widths(44, 16, 6)
    for c in m.CASES:
        d = M["cases"][c]["dcf"]
        F = M["cases"][c]["f"]
        s.title(f"{m.CASE_NAME[c]} case: discounted cash flow at 14.0%, terminal growth 1.5%").head("Line", "FY2027E", "FY2028E", "FY2029E", "Terminal", est_from=1)
        s.row("Adjusted EBITDA", F["Adjusted EBITDA"][1:])
        s.row("Tax on operating income at 27%", [-(F["Adjusted EBITDA"][i] - F["Depreciation and amortization"][i]) * m.TAX for i in (1, 2, 3)])
        s.row("Capex", [-x for x in F["Capex"][1:]])
        s.row("Unlevered free cash flow", F["Unlevered free cash flow"][1:] + [d["tv"]], key=f"dcf-{c}-fcf")
        s.row("Discount factor", d["factors"] + [d["factors"][2]], '0.0000')
        s.row("Present value", d["pv"] + [d["pv_tv"]], key=f"dcf-{c}-pv")
        s.row("Enterprise value (DCF)", [d["ev"]], key=f"dcf-{c}-ev", bold=True, note="Recomputed from whole-dollar cash flows; v01 value on the Valuation sheet")
        s.row("Terminal value share", [d["tv_share"]], PCT, key=f"dcf-{c}-tvs")
    s.title("Base case, DCF-only equity value: discount rate x terminal growth (v01 table)").head("Discount rate", *[f"{g:.1%}" for g in m.GROWTHS])
    for r, vals in zip(m.RATES, M["dcf_growth"]):
        s.row(f"{r:.0%}", vals, key=f"dcfg-{r}")
    s.title("Base case, DCF-only equity value: discount rate x exit multiple on FY2029E EBITDA").head("Discount rate", *[f"{x:.1f}x" for x in m.EXIT_MULTIPLES])
    for r, vals in zip(m.RATES, M["dcf_exit"]):
        s.row(f"{r:.0%}", vals, key=f"dcfx-{r}")
    s.row("Exit multiple implied by 1.5% growth", [M["implied_exit"]], MULT, key="implied-exit")

    s = S("Matrices").widths(30, 15, 8)
    for key, mx in M["matrices"].items():
        s.title(f"{mx['name']} on FY2027E {mx['line'].lower()}: equity value" + (" (enterprise value less 2,705,000)" if mx["deduct"] else ""))
        s.head("Row", f"FY2027E {mx['line'].lower()}", *[f"{x:.2f}x" for x in mx["mults"]])
        for lab, v, bold, vals in mx["rows"]:
            s.row(lab, [v] + vals, key=f"mx-{key}-{lab}", bold=bold)
        s.row("Multiple implied by the base price", [mx["implied"]], MULT, key=f"mx-{key}-implied")

    s = S("Sensitivities").widths(40, 15, 6)
    s.title("EV / EBITDA multiple x share of projector catch-up deducted: equity value, base case").head("Multiple", *[f"{x:.0%}" for x in m.SHARES])
    for x, vals in zip(m.EXIT_MULTIPLES, M["mult_catchup"]):
        s.row(f"{x:.1f}x", vals)
    s.title("Projector catch-up deducted x gift cards deducted: equity value, base case").head("Catch-up deducted", *[f"Gift cards {x:.0%}" for x in m.SHARES])
    for x, vals in zip(m.SHARES, M["catchup_gift"]):
        s.row(f"{x:.0%} of 990,000", vals, key=f"cg-{x}")
    s.title("Attendance growth FY2027E to FY2029E x film rental: equity value (v01 app run)").head("Attendance growth", *[f"{x:.0%}" for x in v01.FILM_RENT_COLS])
    for k, vals in v01.ATTENDANCE_FILM.items():
        s.row(k if isinstance(k, str) else f"{k:+.1%}", vals)
    s.title("Debt repaid at close or left in place: buyer cash at closing").head("Case", "Equity price", "Debt stays", "Debt repaid at close")
    for c in m.CASES:
        p, q = M["repay"][c]
        s.row(m.CASE_NAME[c], [p, p, q])

    s = S("Returns").widths(30, 15, 10)
    for entry, label in (("offer", "the client's offer of 2,000,000"), ("base", "our base price")):
        R = M["returns"][entry]
        s.title(f"Buyer returns, bought at {label}: equity in {R['invested']:,.0f} (price + 990,000 projectors + 120,000 payables catch-up), Dec 31, 2025 to Dec 31, 2029")
        s.head("Exit multiple", "Exit equity bear", "Exit equity base", "Exit equity bull", "Multiple of money bear", "base", "bull", "IRR bear", "base", "bull")
        for x, cells in R["rows"]:
            s.row(f"{x:.1f}x FY2029E EBITDA", [cells[c][0] for c in m.CASES] + [cells[c][1] for c in m.CASES], key=f"ret-{entry}-{x}")
            for j, c in enumerate(m.CASES):
                s.ws.cell(s.r, 5 + j, cells[c][1]).number_format = MULT  # the money multiple, kept to the cent (row() rounds whole dollars)
                s.ws.cell(s.r, 8 + j, cells[c][2]).number_format = PCT

    s = S("Football field").widths(24, 15, 4).head("Method", "Low", "Base", "High")
    for k, v in M["football"].items():
        s.row(k, v, key="ff-" + k)
    s.row("Client's offer", [m.OFFER] * 3, key="ff-offer")

    s = S("Checks").widths(100, 10, 1).head("Check", "Result")
    for text, ok in M["checks"]:
        s.row(text, ["Pass" if ok else "FAIL"], "@")
    s.title("Findings from the v02 model review").head("Priority", "Finding", "Detail", "What to do")
    for pri, head, detail, todo in M["findings"]:
        s.r += 1
        for i, v in enumerate((pri, head, detail, todo)):
            s.ws.cell(s.r, i + 1, v)
    for ws in wb.worksheets:
        ws.freeze_panes = "B2" if ws.title not in ("Read me",) else None
    wb.save(path)
    return REF
