#!/usr/bin/env python3
"""Build Project Intermission's money and research pages and its v02 workpaper from one model.

    python projects/intermission/build/make.py                      # rewrite the four screens
    python projects/intermission/build/make.py --xlsx <folder>      # also write the v02 price workbook, the data pack and the comparables sheet there

Rewrites Main (Deal overview), Financials, Model (Valuation and model), Scenarios (Three scenarios), Dashboard, Comparables, Geography, Evidence and
Documents in projects/intermission/screens in
Project Thermostat's layout, then draws their charts (tools/charts/update_charts.py). <main> is replaced; the nav and project menu are the default deal's (tools/deal_nav.py).
The screens stay literal markup: edit them by hand if you like, but a rerun of this script overwrites the eight.
Standard library plus openpyxl (backend/requirements.txt).
"""
import json, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deal_json, model, packs, pages, pages2, workbook  # noqa: E402
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import deal_nav  # noqa: E402

SCREENS = HERE.parent / "screens"
MAIN_OPEN = '<main style="flex: 999 1 560px; min-width: 0; padding: 28px 32px 48px; box-sizing: border-box; display: flex; flex-direction: column; gap: 20px">'
BUILD = {"Main.dc.html": (pages.main_page, 3400), "Financials.dc.html": (pages.financials_page, 9600),
         "Model.dc.html": (pages.model_page, 11500), "Scenarios.dc.html": (pages.scenarios_page, 2350),
         "Dashboard.dc.html": (pages.dashboard_page, 1900),
         # second batch: research pages, same layout
         "Comparables.dc.html": (pages2.comparables_page, 2700), "Geography.dc.html": (pages2.geography_page, 3700),
         "Evidence.dc.html": (pages2.evidence_page, 5200), "Documents.dc.html": (pages2.documents_page, 2700),
         "Questions.dc.html": (pages2.questions_page, 2400)}


def splice(old: str, sections: list, height: int) -> str:
    start = old.index("<main")
    end = old.index("</x-dc>")
    page = old[:start] + MAIN_OPEN + "\n\n" + "\n\n".join(sections) + "\n\n</main>\n</div>\n" + old[end:]
    return re.sub(r'(data-props=\'\{"\$preview":\{"width":1440,"height":)\d+', rf"\g<1>{height}", page)


def main():
    M = model.build()
    bad = [t for t, ok in M["checks"] if not ok]
    if bad:
        sys.exit("model checks fail:\n" + "\n".join(bad))
    out = pathlib.Path(sys.argv[sys.argv.index("--xlsx") + 1]) if "--xlsx" in sys.argv else pathlib.Path(tempfile.mkdtemp())
    xlsx = out / f"{workbook.NAME}.xlsx"
    workbook.write(M, xlsx)  # also fills workbook.REF, the cell of each figure the screens cite
    if "--xlsx" in sys.argv:  # the seller data pack and comparables sheet behind the workbook buttons
        packs.write_datapack(out / f"{packs.DATAPACK}.xlsx")
        packs.write_comparables(out / f"{packs.COMPS}.xlsx")
    deal_json.write(M, HERE.parents[2] / "backend" / "app" / "deals" / "intermission.json")  # answers and dashboard settings
    canvas_path = SCREENS / "canvas.json"
    canvas = json.loads(canvas_path.read_text(encoding="utf-8"))
    for name, (build, height) in BUILD.items():
        f = SCREENS / name
        f.write_text(splice(f.read_text(encoding="utf-8"), build(M), height), encoding="utf-8")
        canvas["boards"][name]["h"] = height
    canvas_path.write_text(json.dumps(canvas, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    deal_nav.apply("intermission", SCREENS)  # the default deal's menu with this deal's name (tools/deal_nav.py)
    # the charts are drawn from the tables just written, by the same tool CI checks them with
    subprocess.run([sys.executable, str(HERE.parents[2] / "tools" / "charts" / "update_charts.py")], check=True, stdout=subprocess.DEVNULL)
    print(f"{len(M['checks'])} model checks pass · wrote {', '.join(BUILD)}" + (f" · workpaper {xlsx}" if "--xlsx" in sys.argv else ""))


if __name__ == "__main__":
    main()
