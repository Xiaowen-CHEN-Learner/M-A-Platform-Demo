"""Every deal with dashboard settings: the engine at its defaults gives the workpaper's own price for each case."""
import json
import pathlib

import pytest

from app import deal_engine, sources

DEALS = [p.stem for p in (pathlib.Path(__file__).parents[1] / "app" / "deals").glob("*.json")
         if "dashboard" in json.loads(p.read_text(encoding="utf-8"))]


def test_some_deal_has_settings():
    assert DEALS


@pytest.mark.parametrize("deal", DEALS)
def test_defaults_reproduce_the_workpaper(deal):
    cfg = sources.deal(deal)["dashboard"]
    for case, want in cfg["check"].items():
        a = deal_engine.defaults(cfg)
        a["case"] = case
        assert abs(deal_engine.price(cfg, a)["equity"] - want) <= 3, case  # the workpaper prints whole dollars


@pytest.mark.parametrize("deal", DEALS)
def test_inputs_are_checked(deal):
    cfg = sources.deal(deal)["dashboard"]
    a = deal_engine.clean(cfg, {"case": "nope", "evil": 1, "client": "2500000"})
    assert a["case"] == "base" and "evil" not in a and a["client"] == 2500000
    with pytest.raises(ValueError):
        deal_engine.clean(cfg, {"client": "1e99"})


@pytest.mark.parametrize("deal", DEALS)
def test_export_has_formulas_and_what_the_dashboard_showed(deal):
    import io
    from openpyxl import load_workbook
    from app import export_deal
    cfg = sources.deal(deal)["dashboard"]
    wb = load_workbook(io.BytesIO(export_deal.build(deal, {"case": "base"})))
    assert wb.sheetnames == SHEETS
    ps = wb["Price"]
    rows = [r for r in ps.iter_rows(min_row=4, values_only=True) if r[0]]
    price = [r for r in rows if str(r[0]).startswith("Price (equity value)")][0]
    assert str(price[1]).startswith("=") and abs(price[2] - cfg["check"]["base"]) <= 3
    assert wb["Sources"].max_row > 2


SHEETS = ["Inputs", "Three statements", "Forecast", "Price", "DCF", "LBO", "Checks", "Sources"]
ERRORS = ("#VALUE!", "#REF!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!", "#NULL!")


def _book(deal, raw, fixed=False):
    import io
    from openpyxl import load_workbook
    from app import export_deal
    return load_workbook(io.BytesIO(export_deal.build(deal, raw, fixed)))


@pytest.mark.parametrize("deal", DEALS)
def test_three_statements_follow_the_reader_and_sit_beside_the_workpaper(deal):
    """Each statement line is a formula on the workpaper's own figure, which is printed beside it with its row."""
    cfg = sources.deal(deal)["dashboard"]
    n = len(cfg["years"])
    for case, c in cfg["cases"].items():
        ts = _book(deal, {"case": case}, True)["Three statements"]
        rows = {ts.cell(r, 1).value: r for r in range(5, ts.max_row + 1) if ts.cell(r, 1).value}
        w0 = n + 4  # the workpaper's side starts one blank column after the model's
        for part, first in (("income", False), ("cashflow", False)):
            for ln in c["statements"][part]:
                r = [x for x in range(5, ts.max_row + 1) if ts.cell(x, 1).value == ln["label"] and ts.cell(x, w0 + n + 1).value == ln["cell"]][0]
                assert [ts.cell(r, w0 + 1 + i).value for i in range(n)] == ln["values"], (case, ln["label"])
                assert all(str(ts.cell(r, 3 + i).value).startswith(f"={ts.cell(r, w0 + 1 + i).coordinate}") for i in range(n)), (case, ln["label"])
        bal = {ln["label"]: ln for ln in c["statements"]["balance"]["lines"]}
        assets, both = rows["Total assets"], rows["Total liabilities and equity"]
        assert [ts.cell(assets, w0 + j).value for j in range(n + 1)] == bal["Total assets"]["values"]
        assert [ts.cell(assets, w0 + j).value for j in range(n + 1)] == [ts.cell(both, w0 + j).value for j in range(n + 1)]  # it balances as given
        assert "Check: assets less liabilities and equity" in rows


@pytest.mark.parametrize("deal", DEALS)
def test_a_change_in_ebitda_reaches_tax_net_income_cash_and_equity(deal):
    ts = _book(deal, {"case": "base", "adj": [10, 0, 0, 0]})["Three statements"]
    f = {ts.cell(r, 1).value: str(ts.cell(r, 3).value) for r in range(5, ts.max_row + 1) if ts.cell(r, 1).value}
    cfg = sources.deal(deal)["dashboard"]
    eb = cfg["returns"]["ebitda"]
    assert "Forecast!" in f[eb] and "Forecast!" in f["Net income"] and "Forecast!" in f[cfg["returns"]["cash"]] and "Forecast!" in f["Total assets"]
    assert "/100" in [v for k, v in f.items() if k.startswith("Tax")][0]  # tax follows at the deal's rate
    assert "Forecast!" not in f["Total revenue"]  # revenue does not move with the EBITDA lever


@pytest.mark.parametrize("deal", DEALS)
def test_fixed_case_model_and_its_checks(deal):
    cfg = sources.deal(deal)["dashboard"]
    for case in cfg["cases"]:
        wb = _book(deal, {"case": case, "client": 1, "adj": [50] * len(cfg["years"])}, True)  # a fixed case takes nothing from the reader but the case
        assert wb.sheetnames == SHEETS
        ins = {wb["Inputs"].cell(r, 1).value: wb["Inputs"].cell(r, 2).value for r in range(4, wb["Inputs"].max_row + 1)}
        assert ins["Client's indicative price"] == cfg["client"] and all(v == 0 for k, v in ins.items() if "% above or below the case" in str(k))
        ck = wb["Checks"]
        lines = {ck.cell(r, 1).value: (ck.cell(r, 2).value, ck.cell(r, 4).value) for r in range(5, ck.max_row + 1) if ck.cell(r, 2).value}
        assert lines["Price equals the workpaper's (it prints whole dollars)"][1] == cfg["check"][case]
        assert abs(lines["LBO return a year equals the workpaper's"][1] - cfg["returns"]["check"][case]["irr"]) < 1e-9
        assert all(str(f).startswith("=") for f, _ in lines.values())
    with pytest.raises(KeyError):
        _book(deal, {"case": "nope"}, True)


@pytest.mark.parametrize("deal", DEALS)
def test_buyer_returns_in_the_settings_are_the_models(deal):
    """The LBO sheet's arithmetic, in plain Python on the settings: it gives the workpaper's own return for each case."""
    cfg = sources.deal(deal)["dashboard"]
    rt = cfg["returns"]
    for case, c in cfg["cases"].items():
        cash = [ln for ln in c["statements"]["cashflow"] if ln["label"] == rt["cash"]][0]["values"][rt["exit_year"]]
        out = rt["exit"] * c["lines"][rt["ebitda"]][rt["exit_year"]] - c["lines"][rt["debt"]][rt["exit_year"]] + cash
        put_in = cfg["client"] + sum(e["amount"] for e in rt["entry"])
        assert abs((out / put_in) ** (1 / rt["years"]) - 1 - rt["check"][case]["irr"]) < 1e-5, case


@pytest.mark.skipif(not __import__("shutil").which("soffice"), reason="LibreOffice is not installed: the formulas are not worked out here")
@pytest.mark.parametrize("deal", DEALS)
def test_every_check_reads_ok_once_the_formulas_are_worked_out(deal):
    import pathlib, subprocess, tempfile
    from openpyxl import load_workbook
    from app import export_deal
    cfg = sources.deal(deal)["dashboard"]
    for case in cfg["cases"]:
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / f"{case}.xlsx"
            src.write_bytes(export_deal.build(deal, {"case": case}, True))
            subprocess.run(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                            "--outdir", f"{tmp}/out", str(src)], check=True, capture_output=True, timeout=180)
            wb = load_workbook(f"{tmp}/out/{case}.xlsx", data_only=True)
        ck = wb["Checks"]
        got = {ck.cell(r, 1).value: ck.cell(r, 2).value for r in range(5, ck.max_row + 1) if ck.cell(r, 2).value}
        assert len(got) >= 5 and set(got.values()) == {"OK"}, (case, {k: v for k, v in got.items() if v != "OK"})
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    assert cell.value not in ERRORS, (case, ws.title, cell.coordinate, cell.value)
