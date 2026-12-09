---
name: Data_processing_Skills
description: Collect, extract, standardize and reconcile buyer and target data from financial statements, Excel files, contracts and other deal documents into one consistent, traceable dataset for M&A analysis. Use at the start of any client M&A workstream and whenever new target or buyer documents arrive.
---

# Data_processing_Skills

**Role in M&A_support_AI:** Skill 1 of 7. It prepares the data foundation that EV_Industry, Competitor, Due_Diligence, Financial_Modelling, Strategic_Fit and Reporting skills build on. Nothing downstream should run on numbers that have not passed through this skill.

**Operating rule:** AI prepares the dataset, analysts verify the extraction and reconciliations, and the client makes the acquisition decision. Every output distinguishes **confirmed facts**, **assumptions** and **unresolved questions**.

---

## 1. Function

| Step | What the skill does |
|---|---|
| **1.1 Collect** | Build an inventory of every document received for the buyer (the client) and the target: annual and interim financial statements, management accounts, trial balances, Excel models and schedules, budgets/forecasts, contracts (customer, supplier, lease, debt, employment), board materials, data-room files. Log source, date, version, author, period covered and reliability (audited / reviewed / management-prepared / unverified). |
| **1.2 Extract** | Pull income statement, balance sheet, cash flow, segment, customer, supplier, headcount, backlog, capex, debt and working-capital data into structured tables. Capture every number with a page/cell/clause reference. Extract contract terms that affect value (pricing, duration, termination, change-of-control, exclusivity, minimum volumes, warranties). |
| **1.3 Standardize** | Convert all figures to one reporting currency, one unit (e.g. USD thousands), one fiscal calendar and one chart of accounts. Align the target's accounting policies with the buyer's where they differ (revenue recognition, lease treatment, capitalized development, inventory costing, depreciation lives). Record every conversion rate, mapping and reclassification. |
| **1.4 Reconcile** | Tie statements to each other (net income → cash flow → balance sheet; subtotals → totals; segment data → consolidated). Tie management accounts to audited statements. Tie data-room schedules (AR aging, inventory listing, fixed-asset register, debt schedule) to the balance sheet. Explain every difference or flag it. |
| **1.5 Flag** | Produce a list of missing data, conflicting figures, unsupported numbers, unusual items and policy differences. Convert these into an information request list for the seller and a question list for management. |
| **1.6 Hand over** | Deliver a clean dataset with a data dictionary, source map, assumption log and change log so every downstream skill works from the same base and any figure can be traced back to its origin. |

## 2. Purpose

Create a **consistent, traceable dataset** so that:
- Buyer and target can be compared like-for-like.
- Every number used in due diligence, valuation and the investment memo has a documented source.
- Gaps and conflicts are surfaced **before** analysis, not discovered in the model or at committee.
- Later updates (new data-room uploads, revised management figures) can be absorbed without rebuilding the analysis.

## 3. How it helps the M&A decision

- **Reduces manual preparation and errors** – analysts spend time verifying, not retyping.
- **Enables accurate comparison** – standardized periods, currencies, units and policies remove false differences between the client and the target.
- **Identifies what to request before proceeding** – the information request list drives the next data-room round and the management Q&A, so diligence and modelling are not built on guesses.
- **Protects the premium check** – the valuation and premium analysis only mean something if the earnings and balance-sheet base is reconciled and adjusted.
- **Supports deal terms** – reconciliation differences and unsupported figures feed directly into price adjustments, representations, warranties and closing conditions.

---

## 4. Inputs

| Input | Typical form | Notes |
|---|---|---|
| Financial statements | PDF, Excel | Audited preferred; mark anything management-prepared |
| Management accounts / trial balances | Excel, CSV | Monthly or quarterly; check period alignment |
| Models, budgets, forecasts | Excel | Keep the seller's version untouched; work on a copy |
| Contracts | PDF, Word | Extract terms into a contract register, not prose summaries |
| Operational data | Excel, CSV | Units sold, capacity, backlog, headcount, customer lists |
| Buyer (the client) data | Same as above | Needed for like-for-like comparison and pro-forma combination |
| Public filings (if target is listed) | 10-K/20-F/annual report | Cross-check against data-room figures |

**Do not** edit original uploads. Work on copies in the project folder and keep the originals as the audit trail.

## 5. Workflow

1. **Inventory first.** Register every file in the Source Register before extracting anything. Assign an ID (e.g. `T-FS-2025-A` = Target, Financial Statements, FY2025, Audited).
2. **Extract to structured tables**, one tab per statement or schedule, with a `Source_ID`, `Page/Cell`, `Period`, `Currency`, `Unit` column on every row.
3. **Build the mapping layer**: target line items → standard chart of accounts → buyer chart of accounts. Keep mappings in a separate table; never overwrite source values.
4. **Standardize** currency (state the rate and date used), units, fiscal periods (calendarize if needed; show the method), and accounting policies (document each adjustment as a bridge item).
5. **Run reconciliation checks** (section 7). Record pass/fail and the explanation for every fail.
6. **Flag** gaps, conflicts and unusual items. Classify each as *Missing*, *Conflicting*, *Unsupported* or *Policy difference*.
7. **Issue the Information Request List** and **Management Question List**.
8. **Freeze a dataset version** (`Dataset_v1.0`, date), publish the data dictionary and hand over to downstream skills.
9. **On new data**, repeat steps 1–7 for the delta, increment the version, and update the change log so Financial_Modelling and Reporting know what moved.

## 6. Outputs

| Output | Content |
|---|---|
| **Source Register** | Every document: ID, name, type, period, version, date received, reliability grade, who provided it |
| **Standardized Financial Dataset** | IS, BS, CF, segment, working-capital, capex, debt, headcount and backlog tables for buyer and target, in common currency/unit/calendar |
| **Mapping & Adjustment Log** | Line-item mappings, reclassifications, policy bridges, FX rates, calendarization method |
| **Reconciliation Report** | Each check run, result, variance, explanation or open flag |
| **Contract Register** | Key terms per contract with clause references and value-relevant flags (change-of-control, termination, exclusivity, minimums) |
| **Data Issues Log** | Missing / conflicting / unsupported / policy items, severity, owner, status |
| **Information Request List** | Numbered requests to the seller, linked to the issue they resolve |
| **Management Question List** | Questions for target management, linked to issues |
| **Data Dictionary** | Definition, source and unit of every field in the dataset |
| **Change Log** | What changed between dataset versions and why |

Every output table carries three status tags on its items: **Confirmed** (ties to an audited or independently verified source), **Assumed** (AI or analyst assumption, with rationale) and **Open** (unresolved question).

## 7. Reconciliation and quality checks

Run and record all of the following; any failure is flagged, never silently fixed.

- Balance sheet balances in every period.
- Net income on the IS equals the starting point of the CF; CF ending cash equals BS cash.
- Opening + movements = closing for equity, debt, PP&E, intangibles, provisions.
- Segment revenue and EBITDA sum to consolidated figures.
- Management accounts for the audited year agree to the audited statements (or the difference is explained).
- Schedules tie to the ledger: AR aging = AR balance; inventory listing = inventory balance; fixed-asset register = PP&E; debt schedule = borrowings.
- Prior-year comparatives in the latest statements match the prior-year statements (restatements are flagged).
- Units and currency are consistent across every table (no mixed thousands/millions, no unconverted local-currency lines).
- Period lengths are consistent (no 13-month years or stub periods treated as full years without annualization notes).
- Contract terms extracted match the clause text on re-read (spot-check a sample).

## 8. Red flags to raise to Due_Diligence_Skills

Hand these across with the source reference rather than interpreting them here:
- Figures that differ between data-room versions of the same document.
- Management accounts materially better than audited results.
- Revenue or margin jumps in the latest unaudited period.
- Large "other" or unexplained reconciling items.
- Missing audited statements, qualified audit opinions or auditor changes.
- Contracts referenced in the financials but absent from the data room.
- Related-party balances or transactions without supporting agreements.
- Customer or supplier lists that do not reconcile to revenue or COGS.

## 9. Boundaries

- This skill **does not** adjust earnings, value the business or judge whether an issue is deal-breaking; it prepares and flags. Judgments belong to Due_Diligence, Financial_Modelling and Strategic_Fit.
- It **does not** fill gaps with estimates unless explicitly asked; if an estimate is needed to proceed, it is labelled **Assumed** with method and rationale.
- It **does not** overwrite seller files or remove source references for brevity.
- Analysts verify every reconciliation and a sample of extractions before the dataset is frozen; the AI's reconciliation report is an input to that review, not a substitute for it.

## 10. Deliverable format

- Dataset: Excel workbook (`FireAndPower_MA_Dataset_vX.Y.xlsx`) with tabs: `Source_Register`, `IS`, `BS`, `CF`, `Segments`, `WC`, `Capex_PPE`, `Debt`, `Headcount`, `Backlog`, `Mapping_Log`, `Reconciliation`, `Contracts`, `Issues_Log`, `Info_Requests`, `Mgmt_Questions`, `Data_Dictionary`, `Change_Log`.
- Summary note (one page): dataset version, documents covered, reconciliation pass rate, count of open issues by severity, top five information requests.
- All figures referenced in the summary carry their `Source_ID`.
