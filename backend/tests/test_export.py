"""The Excel model behind Project Thermostat's dashboard and its three fixed cases (backend/app/export_xlsx.py).

The numbers themselves are formulas, evaluated by Excel. These tests check the workbook is wired to its inputs and starts
from the deal's model settings (backend/app/deals/thermostat.json, `model`, which tools/deal_model.py reads from the price
workbook); that those settings give the workpaper's own price and cash flow value for each case; and, where LibreOffice is
installed, that every line of each fixed case's Checks sheet reads OK once the formulas are worked out."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import io
import pathlib
import shutil
import subprocess
import tempfile

import pytest
from openpyxl import load_workbook

from app import export_xlsx, sources

FIXED = {"rev0": 11743070.37, "ebitda0": 1012858.59, "ni0": 859638.11, "am0": 168802, "rev25": 9060135, "int": 131620.48, "pt0": 608205,
         "tax0": 24300, "nd": 2036225.27, "nwc0": 2526035.45, "wip0": 2068430.55, "inv0": 1263905.18}
BASE = {"fixed": FIXED, "years": [{"g": 4, "m": 9.4}, {"g": 4, "m": 10.2}, {"g": 4, "m": 11}], "year": "2029", "tyear": "2029", "method": "exit",
        "levers": {"pe": 3.8, "ps": 0.24, "eve": 4.1, "pfcf": 3.8, "wpe": 100 / 3, "wps": 100 / 3, "wev": 100 / 3, "wipwd": 20, "invwd": 20,
                   "fees": 0, "debt": 0, "client": 4000000, "dr": 18, "xm": 5, "lg": 3, "ctax": 23}}
SHEETS = ["Inputs", "Three statements", "Price", "DCF", "LBO", "Checks", "Sources"]
ERRORS = ("#VALUE!", "#REF!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
M = sources.deal()["model"]
CASES = list(M["cases"])


def _book(inputs):
    return load_workbook(io.BytesIO(export_xlsx.build(inputs)))


def _case(case):
    return load_workbook(io.BytesIO(export_xlsx.build_case(case)))


def _inputs(wb):
    ws = wb["Inputs"]
    return {ws.cell(r, 1).value: ws.cell(r, 2).value for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value}


def _labels(ws):
    return {ws.cell(r, 1).value: r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value}


def test_sheets_and_new_inputs():
    wb = _book(BASE)
    assert wb.sheetnames == SHEETS
    got = _inputs(wb)
    assert got["Write-down of work in progress"] == 0.2 and got["Write-down of inventory"] == 0.2
    assert got["Discount rate, cash flow value"] == 0.18 and got["Exit multiple on terminal-year EBITDA"] == 5
    assert got["Long-run growth, perpetuity method"] == 0.03 and got["Cash tax rate on EBIT, cash flow value"] == 0.23
    assert got["Terminal year for the cash flow value"] == "FY2029"
    assert got["Terminal value method shown as the cash flow value"] == export_xlsx.EXIT
    # what the dashboard does not offer is held as the workpaper sets it, and can be changed in the workbook
    assert got["Capital expenditure as % of amortization"] == 1 and got["Dividends paid each forecast year"] == 0


def test_every_result_is_a_formula():
    wb = _book(BASE)
    for sheet, first in (("Price", 4), ("DCF", 17)):
        ws = wb[sheet]
        for r in range(first, 34 if sheet == "DCF" else ws.max_row + 1):
            if ws.cell(r, 1).value:
                assert str(ws.cell(r, 2).value).startswith("="), (sheet, r)
    price = {wb["Price"].cell(r, 1).value: wb["Price"].cell(r, 2).value for r in range(4, 19)}
    assert price["PRICE: equity value"] == "=B11+B12"
    wd = price["Less write-down of work in progress and inventory"]
    assert "Inputs!" in wd and "'Three statements'!$C$29" in wd and "'Three statements'!$C$30" in wd  # cells, not typed numbers
    assert wb["DCF"]["B27"].value == "=Price!B12"  # the same write-down comes off both values


def test_method_and_terminal_year_follow_the_request():
    wb = _book({**BASE, "method": "perp", "tyear": "2027"})
    got = _inputs(wb)
    assert got["Terminal value method shown as the cash flow value"] == export_xlsx.PERP
    assert got["Terminal year for the cash flow value"] == "FY2027"
    late = _inputs(_book({**BASE, "tyear": "2035"}))  # beyond a three-year forecast: falls back to its last year
    assert late["Terminal year for the cash flow value"] == "FY2029"
    assert _inputs(_book({**BASE, "tyear": "2026"}))["Terminal year for the cash flow value"] == "FY2026"  # the actual year: no forecast


def test_a_page_loaded_before_the_change_still_exports():
    old = {**BASE, "levers": {k: v for k, v in BASE["levers"].items() if k not in ("wipwd", "invwd", "dr", "xm", "lg", "ctax")}}
    old["levers"].update({"wipconv": 70, "invuse": 100})
    old.pop("tyear"), old.pop("method")
    got = _inputs(_book(old))
    assert abs(got["Write-down of work in progress"] - 0.3) < 1e-9 and got["Write-down of inventory"] == 0
    assert got["Discount rate, cash flow value"] == 0.18 and got["Exit multiple on terminal-year EBITDA"] == 5


def test_three_statements_start_from_the_workpaper_and_forecast_by_formula():
    wb = _book({**BASE, "years": BASE["years"] + [{"g": 3, "m": 11}, {"g": 3, "m": 11}]})  # a five-year horizon
    st = wb["Three statements"]
    assert [st.cell(4, c).value for c in range(2, 9)] == ["FY2025", "FY2026", "FY2027", "FY2028", "FY2029", "FY2030", "FY2031"]
    rows = _labels(st)
    for line in list(M["income"].values()) + list(M["balance"].values()):  # the two actual years are the workpaper's figures, with their cells
        r = rows[line["label"]]
        assert [st.cell(r, 2).value, st.cell(r, 3).value] == line["values"], line["label"]
        assert st.cell(r, 9).value == line["cells"], line["label"]
        assert int(line["cells"].split(":")[0][1:]) == r  # same row as the workpaper's forecast tab
    for r in range(6, 82):  # every forecast cell is a formula
        if st.cell(r, 1).value and st.cell(r, 4).value is not None:
            for c in range(4, 9):
                assert str(st.cell(r, c).value).startswith("="), (r, c)
    inp = _labels(wb["Inputs"])
    y = inp["Forecast levers by year"] + 1
    assert st["D6"].value == f"=Inputs!$B${y}" and st["H7"].value == f"=Inputs!$C${y + 4}"
    assert st["D10"].value == "=C10*(1+D6)" and st["D15"].value == "=D10*D7" and st["H44"].value == "=G44+H20-H23"


def test_the_starting_figures_are_the_servers_own():
    """A request cannot change the workpaper's figures: what a page sends as `fixed` is not used."""
    forged = {**BASE, "fixed": {k: 1 for k in FIXED}}
    a, b = _book(BASE)["Three statements"], _book(forged)["Three statements"]
    assert [[c.value for c in row] for row in a.iter_rows(min_row=5, max_row=81)] == [[c.value for c in row] for row in b.iter_rows(min_row=5, max_row=81)]
    assert a["C10"].value == M["income"]["rev"]["values"][1]


def test_lbo_reads_the_inputs_and_the_statements():
    wb = _book(BASE)
    lb, inp = wb["LBO"], _labels(wb["Inputs"])
    client = inp["Client's indicative price"]
    assert lb["B6"].value == f"=Inputs!$B${client}"  # the purchase price is the client's price
    assert lb["B14"].value == f"=Inputs!$B${inp['Exit multiple on terminal-year EBITDA']}" and lb["B12"].value == f"=Inputs!$B${inp['Terminal year for the cash flow value']}"
    assert lb["B21"].value == "=B19-B20" and lb["B37"].value == "=B23"
    assert lb["C28"].value == "='Three statements'!D15" and lb["C30"].value == "=SUM('Three statements'!D53:D57)"
    assert lb["C32"].value == "=-MAX(0,B37)*$B$9" and lb["C37"].value == "=B37-(C35-(B36-C36))"
    for r in (42, 43, 44, 45, 47, 48):
        assert str(lb.cell(r, 2).value).startswith("="), r
    assert wb["Checks"]["B8"].value.startswith("=IF(ABS(LBO!B22-LBO!B19)")


@pytest.mark.parametrize("case", CASES)
def test_fixed_cases_are_the_workpapers(case):
    wb = _case(case)
    assert wb.sheetnames == SHEETS
    c = M["cases"][case]
    inp, ws = _labels(wb["Inputs"]), wb["Inputs"]
    y = inp["Forecast levers by year"] + 1
    assert [ws.cell(y + i, 2).value for i in range(3)] == c["growth"] and [ws.cell(y + i, 3).value for i in range(3)] == c["margin"]
    got = _inputs(wb)
    assert got["Write-down of work in progress"] == 0 and got["Client's indicative price"] == M["settings"]["client"]["value"]
    ck = wb["Checks"]
    lines = {ck.cell(r, 1).value: (ck.cell(r, 2).value, ck.cell(r, 4).value) for r in range(5, ck.max_row + 1) if ck.cell(r, 2).value}
    assert lines["Price equals the workpaper's"][1] == c["check"]["price"]
    assert lines["Cash flow value, exit multiple, equals the workpaper's"][1] == c["check"]["dcf_exit"]
    assert all(str(f).startswith("=") for f, _ in lines.values()) and len(lines) == 15


def test_a_malformed_request_still_gives_a_workbook_at_the_workpapers_settings():
    for bad in ({}, {"years": "abc", "levers": 7}, {"years": [1, None, {"g": "x", "m": 1e99}], "levers": {"pe": "NaN", "client": None}, "year": 9, "tyear": []}):
        wb = _book(bad)
        assert wb.sheetnames == SHEETS
        got = _inputs(wb)
        assert got["Discount rate, cash flow value"] == 0.18 and got["Forward year for the multiples"].startswith("FY20")


def _forecast_levers(wb):
    inp, ws = _labels(wb["Inputs"]), wb["Inputs"]
    y, g, mg = inp["Forecast levers by year"] + 1, [], []
    while str(ws.cell(y, 1).value or "").startswith("FY"):
        g.append(ws.cell(y, 2).value)
        mg.append(ws.cell(y, 3).value)
        y += 1
    return g, mg


def test_a_request_with_no_years_gets_the_workpapers_own_forecast():
    """The dashboard always sends its years. A request without them is held at the workpaper's forecast, as its levers are:
    the case it names, otherwise the base case, as a deal with dashboard settings does. Never one year at a 0% margin."""
    for sent, case in (({}, "base"), ({"years": "abc", "levers": 7}, "base"), ({"years": []}, "base"), ({"case": "bull"}, "bull"),
                       ({"case": "bear", "levers": {"client": 1500000}}, "bear"), ({"case": ["x"]}, "base"), ({"case": "nope"}, "base")):
        wb = _book(sent)
        assert _forecast_levers(wb) == (M["cases"][case]["growth"], M["cases"][case]["margin"]), sent
        got = _inputs(wb)
        assert got["Forward year for the multiples"] == M["settings"]["year"]["value"] == got["Terminal year for the cash flow value"]
        # the same model as the fixed case, formula for formula; only the comparisons with the workpaper are left out
        fixed = _case(case)
        for name in ("Three statements", "Price", "DCF", "LBO"):
            for row in fixed[name].iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        assert wb[name][cell.coordinate].value == cell.value, (sent, name, cell.coordinate)
        ck = wb["Checks"]
        assert len([r for r in range(5, ck.max_row + 1) if ck.cell(r, 2).value]) == 5
    assert _inputs(_book({"case": "bear", "levers": {"client": 1500000}}))["Client's indicative price"] == 1500000
    # years that are sent are used as sent, zeros included, whatever case is named
    assert _forecast_levers(_book({"case": "bull", "years": [{"g": 0, "m": 0}]})) == ([0], [0])
    assert _forecast_levers(_book(BASE)) == ([0.04, 0.04, 0.04], [0.094, 0.102, 0.11])


def test_growth_and_margin_reach_the_workbook_as_typed():
    """The dashboard does not cap growth or margin, so the workbook does not either: a download shows what the screen showed.
    (Until 8 Dec 2026 both were held to 100% here, so a case typed above that gave a different price in Excel.)"""
    wb = _book(dict(BASE, years=[{"g": 150, "m": 10}, {"g": -150, "m": -150}, {"g": 250, "m": 150}]))
    assert _forecast_levers(wb) == ([1.5, -1.5, 2.5], [0.10, -1.5, 1.5])


def test_the_model_settings_are_from_the_workbook_the_deal_cites():
    """A new version of the price workbook means rerunning tools/deal_model.py: the block must not lag behind the deal."""
    d = sources.deal()
    assert M["workbook"] == d["workbook"] and M["sheet"] in d["gid"]
    for case in CASES:
        assert M["cases"][case]["check"]["tab"] in d["gid"], case
    for line in list(M["income"].values()) + list(M["balance"].values()):
        assert len(line["values"]) == 2 and all(isinstance(v, (int, float)) for v in line["values"]) and ":" in line["cells"]


def test_unknown_case_and_deal_without_settings():
    with pytest.raises(KeyError):
        export_xlsx.build_case("nope")
    with pytest.raises(ValueError):
        export_xlsx.model("no-such-deal")


def _reference(case):
    """The price and cash flow value worked out in plain Python from the model settings, the way the workbook's formulas do."""
    v = lambda k: M["income"].get(k, M["balance"].get(k))["values"]  # noqa: E731
    s = {k: x["value"] for k, x in M["settings"].items()}
    c = M["cases"][case]
    rev0, dc0 = v("rev")[1], v("dc")[1]
    am_ratio = (v("amdc")[0] + v("amopex")[0]) / v("rev")[0]
    ebitda25 = v("rev")[0] - v("dc")[0] - v("opex")[0] + v("amdc")[0]
    pt25 = ebitda25 - (v("amopex")[0] + v("amdc")[0]) - v("int")[0]
    tax_rate = v("tax")[0] / pt25
    nd = v("od")[1] + v("loc")[1] + v("term")[1] - v("cash")[1] + s["other"]
    wc = lambda rev: (v("rec")[1] + v("wip")[1] + v("inv")[1]) / rev0 * rev - v("ap")[1] / dc0 * (dc0 / rev0 * rev)  # noqa: E731
    rev, out, prev_wc = rev0, [], wc(rev0)
    for g, m in zip(c["growth"], c["margin"]):
        rev *= 1 + g
        ebitda, am = rev * m, am_ratio * rev
        pt = ebitda - am - v("int")[1]
        ni = pt - max(0, pt) * tax_rate
        ufcf = ebitda - max(0, ebitda - am) * s["ctax"] - (wc(rev) - prev_wc) - am * s["capex"]
        out.append((rev, ebitda, ni, ufcf))
        prev_wc = wc(rev)
    rev, ebitda, ni, ufcf = out[-1]
    price = s["wpe"] * s["pe"] * ni + s["wps"] * s["ps"] * rev + s["wev"] * (s["eve"] * ebitda - nd)
    pv = sum(x[3] / (1 + s["dr"]) ** (i + 1) for i, x in enumerate(out))
    f = (1 + s["dr"]) ** len(out)
    return price, pv + s["xm"] * ebitda / f - nd, pv + max(0, ufcf) * (1 + s["lg"]) / (s["dr"] - s["lg"]) / f - nd, out


@pytest.mark.parametrize("case", CASES)
def test_the_settings_give_the_workpapers_price_and_cash_flow_value(case):
    """The figures tools/deal_model.py read are enough, and right: they give the workpaper's own answers to the dollar."""
    k = M["cases"][case]["check"]
    price, exit_value, perp_value, years = _reference(case)
    assert abs(price - k["price"]) < 1 and abs(exit_value - k["dcf_exit"]) < 1 and abs(perp_value - k["dcf_perp"]) < 1
    for i, (rev, ebitda, ni, _ufcf) in enumerate(years):
        assert abs(rev - k["lines"]["rev"][i]) < 1 and abs(ebitda - k["lines"]["ebitda"][i]) < 1 and abs(ni - k["lines"]["ni"][i]) < 1


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice is not installed: the formulas are not worked out here")
@pytest.mark.parametrize("case", CASES)
def test_every_check_reads_ok_once_the_formulas_are_worked_out(case):
    """With LibreOffice: recalculate the fixed case and read its Checks sheet. Every line compares the model with itself
    or with the workpaper (price, cash flow value both ways, and seven lines of the last forecast year)."""
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / f"{case}.xlsx"
        src.write_bytes(export_xlsx.build_case(case))
        subprocess.run(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                        "--outdir", f"{tmp}/out", str(src)], check=True, capture_output=True, timeout=180)
        wb = load_workbook(f"{tmp}/out/{case}.xlsx", data_only=True)
    ck = wb["Checks"]
    got = {ck.cell(r, 1).value: ck.cell(r, 2).value for r in range(5, ck.max_row + 1) if ck.cell(r, 2).value}
    assert len(got) == 15 and set(got.values()) == {"OK"}, {k: v for k, v in got.items() if v != "OK"}
    assert abs(wb["Price"]["B13"].value - M["cases"][case]["check"]["price"]) < 1
    assert isinstance(wb["LBO"]["B48"].value, float) and wb["LBO"]["B21"].value == M["settings"]["client"]["value"]
    for ws in wb.worksheets:  # no formula error anywhere
        for row in ws.iter_rows():
            for cell in row:
                assert cell.value not in ERRORS, (ws.title, cell.coordinate, cell.value)
