# M&A Platform Demo

**[Open the live demo site →](https://xiaowen-chen-learner.github.io/M-A-Platform-Demo/)** Click through every screen in your browser; nothing to install.

A demonstration copy of **Diligence Workspace**, an AI-led M&A due-diligence and valuation platform: one place to take a
deal from the seller's first documents to an investment committee memo, with every figure traced to its source and
every claim carrying an evidence label.

**Everything in this repository is demonstration data.** The client (Building Controls Company), the targets
(DEF Holdings / UVW and ABC Cinemas), the peers and every figure were invented to show how the platform works.
Nothing here comes from a real transaction, and any resemblance to a real company is coincidental.

## What the platform does

| | |
|---|---|
| **Evidence first** | Every claim keeps a status label (verified_public_record, company_claim, management_provided_unreconciled, requires_verification and more). A company claim is never shown as fact. |
| **Quality of earnings** | Statements are extracted fact by fact and checked for arithmetic; open questions are numbered, prioritised and tied to the document that would settle each one. |
| **Valuation** | Base, bull and bear cases with a three-statement forecast, price by multiples, a DCF with two terminal-value methods and an LBO. Each case downloads as an Excel model with live formulas and a checks sheet. |
| **Adjustable dashboard** | A reader moves growth, margin, multiples, write-downs and the client's price and sees every dependent figure follow, then downloads their own case as the same Excel model. |
| **Gates and approvals** | Work is released through gates; the person or agent that submits an item cannot approve it. |
| **Controls** | Sign-in with Google or Microsoft, three roles checked on every page, file and API route, an audit log that records who did what and never the content, and an AI-compliance gate worked out per deal. |
| **Deal repository** | Every deal and its comparables are stored the same way, so a new deal is compared with past targets and peer sets. |

## The two demo deals

| Deal | What it shows |
|---|---|
| **Project Thermostat** (default, `screens/`) | A commercial HVAC and refrigeration service business with a maintenance-contract division, in Canadian dollars. The full set of 22 screens. |
| **Project Intermission** (`projects/intermission/`) | A cinema acquisition in US dollars, generated from a model by `projects/intermission/build/`. Shows that a second deal gets every feature. |

## See it

No install is needed beyond Python 3.12.

```bash
python tools/build_static.py                         # builds site/, a click-through copy of Project Thermostat
python tools/build_static.py --project intermission  # builds site-intermission/
```

Open `site/index.html` in any browser. The click-through copy shows every screen. The live panels (case switch,
editable client's price, adjustable dashboard, Excel downloads, audit log) need the backend, described below.

## Where things are

| Path | What it is |
|---|---|
| `screens/*.dc.html` | The 22 screens of the default deal. Every table row, card and label is literal, hand-editable HTML |
| `screens/canvas.json` | Screen order and layout |
| `projects/<name>/screens/` | A second deal built with the same tools and checks |
| `backend/` | The app: sign-in, roles, audit log, Drive reader, Excel model export, compliance gate, model gateway (FastAPI) |
| `backend/app/deals/` | One file per deal: its sourced answers and the settings its dashboard and Excel models run on |
| `backend/live/` | The live panels added to the screens in the deployed build |
| `tools/check.py` | Rule checks that run on every pull request |
| `tools/charts/` | Redraws the charts from the tables beside them, and checks they still agree |
| `tools/build_static.py` | Builds the click-through site |
| `docs/` | Design notes: model gateway, audit-log hand-over, request tracker, ask the evidence |
| `Skills/` | The seven analyst skills the workflow is organised around |
| `infra/` | One-time Google Cloud setup scripts for your own copy |

| Screen file | Module |
|---|---|
| Main | 01 Deal overview |
| Evidence | 02 Research & evidence |
| Documents | 03 Documents |
| Financials | 04 Financials / QoE |
| Scenarios | 05 Three scenarios |
| Dashboard | 06 Adjustable dashboard |
| Leadership | 07 Leadership & key people |
| Model | 08 Valuation & model |
| Legal | 09 Legal & regulatory |
| Geography | 10 Reputation & geography |
| Workforce | 11 Workforce |
| Approvals | 12 Gates & approvals |
| Reports | 13 Reports & IC memo |
| Comparables, Questions, Requests, Ask | Appendix A1 to A4 |
| Projects, Repository, Templates, Settings | Project picker, deal repository, templates, settings & access |

## Check it

```bash
python tools/check.py                                   # screen rules; charts still match their tables
python -m pip install -r backend/requirements.txt pytest
python -m pytest -q backend/tests                       # no network: Drive, sign-in and models are stand-ins
```

## Run your own copy

The backend is a small FastAPI app that serves the built site and reads a deal's workpapers from a Google shared
drive as the signed-in person. `.github/workflows/deploy.yml` builds it and deploys it to Cloud Run; it does nothing
until you set the repository variables it names and start it yourself. Fill in your own folder IDs, sign-in
allowlist and tenant there. `infra/` holds the one-time setup scripts and `docs/AUDIT_HANDOVER.md` the audit-log
set-up. No secret belongs in this repository: they live in Secret Manager.

Without a drive behind it the deployed app still shows every screen; the panels that read workpapers say that no
file is connected.

## Team

Built by Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp and An Pham, with equal credit.

This repository is shared to demonstrate the platform. Please get in touch before reusing the code.
