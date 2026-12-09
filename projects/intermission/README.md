# Project Intermission (project pack)

A fictional cinema acquisition scenario for coursework. ABC Cinemas, XYZ Realty, Buyer Co. and the nine peers are invented. Market data is real and each item cites a source on the Sources screen. Every figure comes from the fictional workpaper `MNA_Data_ProjectIntermission_PriceScenarios_v02` (02_Data_and_Models), which keeps every v01 figure and adds the statements, grids and checks below.

This pack holds no Project Thermostat content and no seller documents.

- `screens/` holds 20 screens in the same literal-markup format as the main app. `screens/canvas.json` is its canvas.
- `build/` holds the model and page generator for ten pages in Project Thermostat's layout: the money pages (Deal overview, Financials, Valuation and model, Three scenarios, Adjustable dashboard) and the research pages (Comparables, Reputation and geography, Research and evidence, Documents, Questions to ask). `python projects/intermission/build/make.py` rewrites those ten screens and draws their charts; add `--xlsx <folder>` to write the v02 workpaper too. Its 44 model checks must pass or it stops.
- `python tools/check.py` checks these screens with every rule that applies to `screens/`.
- `python tools/charts/update_charts.py` redraws the charts from the tables next to them.
- `python tools/build_static.py --project intermission` builds `site-intermission/`. It never adds the live Drive panels.

Team: Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp, An Pham.
