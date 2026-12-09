# CLAUDE.md — rules for any Claude editing this repo

This repo is a demonstration copy of the M&A Diligence Platform (Diligence Workspace): a reusable, AI-led due-diligence
and valuation platform. Every deal in it is invented: Project Thermostat (default, `screens/`) and Project Intermission
(`projects/intermission/`).

## Demo data only
- Never add a real company's figures, documents, names or contact details to this repository. It is public.
- Project Thermostat's target is "DEF Holdings / UVW" (or "DEF / UVW") and its client is "Building Controls Company". Peers are coded
  (Peer 1, Platform A). Keep it that way: no real firm is named as a target, a client or a peer.
- A figure you add or change must follow from the deal's own dataset (`backend/app/deals/<deal>.json` and the tables on its screens),
  so the screens, the dashboard and the Excel models keep agreeing.

## Every deal gets every feature
- Project Intermission has everything Project Thermostat has, and so will any later deal. A change to one deal's functionality (a live
  panel, a button, a page, a chart, a number look-up, an export) is made for every deal in the same pull request.
- Build features from each deal's data (`backend/app/projects.json` and the deal's own screens and workpapers), not from one deal's
  figures, names or currency written into the code.
- How it works opens with "Everything the app does", one list for every deal, written by `tools/app_guide.py`. Every build rewrites the
  section, and a test fails if a screen, live panel or /api/ call has no line (run `python tools/app_guide.py`).
- Project Thermostat's screens are the app's default page setup. Every deal's Deal overview follows it, and every deal's menu is
  Thermostat's menu, written by `tools/deal_nav.py` from `screens/Main.dc.html`; a test fails if a deal's menu differs.
- Three scenarios (05) holds a deal's fixed base, bull and bear cases and the buttons that download its workbooks; the Adjustable
  dashboard (06) holds the inputs and the reader's own download.
- A deal's 'why this value' answers and its dashboard settings live in `backend/app/deals/<deal>.json`. Every deal's Excel downloads
  are the same kind of model: three statements, DCF and LBO with live formulas and a Checks sheet. Tests check that the settings give
  the deal file's price for each case.

## Backend rules
- Read-only by design: read the project folder, download, and upload only into the upload folder. Do not add edit, move or delete endpoints.
- Drive calls run as the signed-in user. Never add a service-account key, OAuth secret or token to the repo, the HTML, or a workflow
  file; secrets live only in Secret Manager.
- Live panels are added only in the deployed build (`build_static.py --live`); the screens stay literal markup. What a reader types
  (the client's price, the dashboard inputs) is kept in the browser tab only: never send it to the server, write it to the Drive or log it.
- Currency: each deal declares its currency once in `backend/app/projects.json`. Every figure for a deal is in that currency and
  nothing is converted anywhere. Never add a conversion.
- Sources are tied to screens by `backend/app/catalog.py` from the file name (`MNA_<Type>_Project<Deal><Topic>_<status>_v##_<initials>`)
  or a `project: …; screens: …` line in the file's Drive description.
- AI inference goes only through `backend/app/inference.py` (see `docs/INFERENCE.md`). No deal is exempt from
  `backend/app/compliance.py`. Do not call a model from anywhere else.
- Audit log (`backend/app/audit.py`): every request writes one line of who did what, never content. A new route needs an action in
  `audit.ROUTES` and in the Action filter of `backend/live/audit_live.html` (a test checks this).
- Roles (`backend/app/access.py`): Administrator, Super user and User. A new screen needs a rule in `access.SCREENS` and a new API
  route an entry in `main.API_SCREEN`; a test checks every screen has one. Who holds a role is managed in the groups, never in the code.

## Workflow
1. Branch from `main`.
2. Edit the files in `screens/`. Each `*.dc.html` file is one screen.
3. If you changed a table that a chart is drawn from, run `python tools/charts/update_charts.py`. Then run `python tools/check.py`,
   then `python tools/build_static.py`. Open `site/index.html` to click through and check your change.
4. Open a pull request. Say what changed.

## Hard rules
- **Editable markup only.** Every table row, card and label is literal HTML. No `<sc-for>`, no data arrays in script, and no `{{holes}}`
  except the project-menu ones `tools/check.py` allows.
- **Inline styles.** Keep the existing inline `style="…"` approach and the existing palette. No external CSS or JS, no `<iframe>`, no emoji icons.
- **Keep `<script src="./support.js"></script>`** in every screen's head exactly as written.
- **Evidence labels.** Keep each claim's status label. A company claim is never shown as fact.
- **Charts follow their tables.** The price range charts and the map markers are drawn by `tools/charts/update_charts.py` from the
  tables on those screens. Never edit chart numbers by hand; `tools/check.py` fails if a chart and its table disagree.
- **Labels are bold** (`font-weight: 600` or more) and **text is 12px or larger**, on every screen, every deal and the live panels.
- **New screens.** Add the file, a `boards` entry and its place in `order` in `screens/canvas.json`, and a link in every screen's nav.
- **Layout.** One canvas, no canvas pages. `launch.view` stays `"canvas"`. `Main.dc.html` (Deal overview) stays first.
- **Writing.** Plain, short, specific.

## Interactive map (Reputation & geography)
- Every marker comes from the "Competitors by region" table on the screen, drawn by `tools/charts/update_charts.py`.
- The base map is baked in: outlines come from public-domain Natural Earth files through `tools/charts/make_basemap.py`. No map tiles,
  map APIs or hosted map libraries.
- The target is never placed on the map; markers sit at a region's main centre, never at an address.

## Do not
- Commit real documents, personal information, credentials or any real company's data.
- Change `tools/check.py` to make a failing check pass. Fix the screen instead.

## Team
Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp, An Pham. Credit all five on any deliverable made from this repo.
