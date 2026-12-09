---
name: Financial_Modelling_Skills
description: Build the client's M&A model for an EV-industry target — revenue-led base / optimistic / conservative forecasts, DCF, trading-comparable and precedent-transaction valuations, acquisition funding, synergies, integration costs and buyer returns — and test whether the proposed price and premium are defensible. Use when the user asks for a forecast, valuation, premium check, funding structure, returns analysis, sensitivity, or any update to the M&A model.
---

# Financial_Modelling_Skills

**Position in M&A_support_AI:** fifth of seven skills. Consumes the standardized dataset from *Data_processing_Skills*, the industry scenarios from *EV_Industry_Skills*, the peer and precedent set from *Competitot_Skills*, and the earnings adjustments from *Due_Diligence_Skills*. Produces the valuation range, premium test, funding view and returns analysis that *Strategic_Fit_Skills* and *Reporting_Skills* build on.

**Division of labour:** AI prepares the model and the analysis; analysts verify every input, formula and calculation; the client makes the acquisition decision. Nothing produced by this skill is a recommendation — it is evidence for one.

---

## 1. Function

1. Build a three-case (base, optimistic, conservative) revenue-led forecast for the target, typically 5 years plus a terminal period.
2. Model the full income statement, working capital, capex, debt schedule and free cash flow for each case.
3. Value the target by three methods — DCF, trading comparables, precedent transactions — and reconcile them into a valuation range.
4. Model the transaction: purchase price, acquisition premium, funding mix, transaction fees, synergies, integration costs, and the resulting pro-forma buyer position.
5. Compute buyer returns (IRR, MOIC, EPS/FCF accretion–dilution, payback) and test them against the client's return requirement.
6. Run sensitivities and scenario stress tests on the assumptions that drive value most.
7. Maintain the approved Excel model so that inputs, calculations and outputs stay separated and traceable.

## 2. Purpose

Translate business assumptions, diligence findings and transaction terms into financial outcomes that can be checked, challenged and updated as information changes.

## 3. How it helps the M&A decision

- Gives the client a defensible valuation range rather than a single point estimate.
- Shows explicitly how much of the proposed price depends on synergies and on optimistic growth.
- Quantifies funding needs, leverage after closing and downside exposure under the conservative case.
- Tells the client whether the deal clears its return hurdle — and under which assumptions it stops clearing it.

---

## 4. Required inputs

Pull from upstream skills first; request from the user only what is missing.

| Input | Source skill | If missing |
|---|---|---|
| Standardized historical financials (3–5 years, single currency and unit) | Data_processing_Skills | Stop. Do not model on raw or unreconciled data. |
| Normalized / adjusted EBITDA and net debt bridge | Due_Diligence_Skills | Model on reported figures and flag "earnings adjustments pending" on every output. |
| Industry volume, price and margin scenarios | EV_Industry_Skills | Use management case as base and flag it as unverified. |
| Peer set with trading multiples; precedent transactions with deal multiples and premiums | Competitot_Skills | Build DCF only; mark comps/precedents as "not yet available". |
| Proposed price, deal structure, funding terms, the client's return hurdle, the client's WACC / cost of debt | The client / user | Ask directly. Do not assume a hurdle rate. |
| Synergy estimates and integration plan | Strategic_Fit_Skills / the client | Model zero synergies in the base case; add synergies as a separate overlay. |

---

## 5. Procedure

### Step 1 — Set up the model structure
- One workbook, separate tabs: `Cover & Change Log` → `Inputs` → `Assumptions by Case` → `Historicals` → `Revenue Build` → `P&L` → `Working Capital` → `Capex & D&A` → `Debt` → `Cash Flow` → `DCF` → `Trading Comps` → `Precedents` → `Football Field` → `Transaction & Funding` → `Synergies & Integration` → `Returns` → `Sensitivities` → `Issues Log`.
- Colour convention: blue = hard-coded input, black = formula, green = link to another tab, red = placeholder or unverified. Never hard-code inside a calculation cell.
- Every input cell carries a comment with its source (document, page, date) or the name of the analyst who supplied it.

### Step 2 — Revenue build (revenue-led, not margin-led)
Model revenue from drivers, not from a growth rate applied to last year:
- **Volume × price** by product line / segment (e.g. units, battery packs, charging ports, kWh delivered, contracted service hours).
- Tie volumes to EV_Industry_Skills demand scenarios; tie prices to industry pricing trends and the target's historical realized price.
- Separate **contracted / backlog revenue** (from Due_Diligence_Skills) from **uncontracted pipeline** and **new business**. Only contracted revenue may be treated as near-certain.
- Three cases:
  - **Base** — management plan, haircut where diligence or industry evidence does not support it.
  - **Optimistic** — upside volumes/prices from the industry upside scenario; only include items with identifiable evidence.
  - **Conservative** — backlog plus a market-share-maintenance assumption; delayed new programmes; price pressure.
- Document for each case which assumptions changed and why.

### Step 3 — Costs, working capital, capex
- Split COGS into variable (materials, cells, logistics) and fixed (plant, labour); model materials cost from commodity / cell-price assumptions where the industry skill provides them.
- Opex by function; separate one-offs identified by Due_Diligence_Skills.
- Working capital on days (DSO, DIO, DPO) benchmarked to the target's history and the peer set.
- Capex split into maintenance and growth; growth capex must correspond to the capacity needed for the revenue build (check implied utilization).
- D&A from a fixed-asset roll-forward, not a % of revenue.

### Step 4 — Valuation (three methods, then reconcile)
**DCF**
- Unlevered FCF for each case; mid-year convention.
- WACC built up explicitly (risk-free, ERP, re-levered beta from peers, cost of debt, target capital structure). Show the build-up; do not import a single number.
- Terminal value by both Gordon growth and exit multiple; present both and flag any gap above ~20 %.
- Report enterprise value, then bridge to equity value using the diligence net-debt bridge (debt, cash, debt-like items, pension, leases, minority interests).
- Sanity checks: implied exit multiple from Gordon growth; terminal value as % of EV (flag if > 75 %); implied perpetual growth from exit multiple.

**Trading comparables**
- Apply EV/Revenue, EV/EBITDA, and (if meaningful) EV/EBIT and P/E from the Competitot_Skills peer set to the target's LTM and NTM figures.
- State why the target should sit above, at or below the peer median (growth, margin, scale, customer concentration, technology).

**Precedent transactions**
- Apply deal multiples from comparable EV-sector acquisitions; show the premium paid in each precedent (where the target was listed) and the control premium implied.
- Note deal-specific factors (strategic buyer, distressed seller, cycle timing) that limit comparability.

**Reconciliation**
- Football-field chart with each method's range; mark the proposed price.
- Write one paragraph explaining why the range is where it is and which method is weighted most, and why.

### Step 5 — Transaction, funding and premium test
- Purchase price → implied EV → implied multiples (LTM, NTM, adjusted EBITDA).
- **Premium test:** compare the proposed price to (a) the DCF base-case value, (b) the comps midpoint, (c) precedent premiums, (d) a "stand-alone + synergies" value. State in one line what share of the premium is covered by stand-alone value, by synergies, and by neither.
- Funding: cash, new debt (with covenants and amortization), equity, earn-out / deferred consideration. Model pro-forma leverage (net debt / EBITDA) and interest cover for the client post-close.
- Transaction fees (advisory, legal, financing) and integration costs as explicit cash outflows, phased by year.
- Synergies: revenue and cost synergies as a separate layer with ramp-up and realization probability; never embedded in the stand-alone forecast.

### Step 6 — Buyer returns
- IRR and MOIC on equity invested (and on total capital), base / optimistic / conservative, with and without synergies.
- EPS accretion–dilution and FCF per share impact for the client, years 1–3.
- Payback period and return on invested capital vs. the client's hurdle.
- State clearly: "The deal meets / does not meet the hurdle under [case] with / without synergies."

### Step 7 — Sensitivities and stress
- Two-way tables: WACC × terminal growth; WACC × exit multiple; revenue growth × EBITDA margin; purchase price × synergy realization.
- Break-even analysis: the price, synergy level or growth rate at which returns fall to the hurdle.
- Downside stress: conservative case with zero synergies and 12-month integration delay — report leverage, covenant headroom and cash position.

### Step 8 — Verification and hand-off
- Run the model checks tab: balance sheet balances, cash flow ties to balance sheet cash, debt schedule ties, no #REF/#DIV, inputs within sanity ranges.
- Analyst sign-off field on each tab; model not released to Reporting_Skills until signed.
- Update `Cover & Change Log` with version, date, what changed, who verified.

---

## 6. Output structure (mandatory)

Every delivery from this skill contains, in this order:

1. **Valuation summary table** — EV and equity value by method and case; proposed price; implied multiples.
2. **Premium test** — one table: proposed price vs. stand-alone value vs. value with synergies; premium % and its coverage.
3. **Funding and pro-forma position** — sources & uses; pro-forma net debt / EBITDA and interest cover years 0–3.
4. **Returns summary** — IRR, MOIC, accretion/dilution, payback, by case, with and without synergies; hurdle pass/fail.
5. **Key sensitivities** — the two or three tables that move value most.
6. **Assumptions register** — every material assumption with: value, source, case it applies to, confidence (confirmed / assumed / unresolved), owner.
7. **Issues log** — open questions for management, diligence or the client, each with the model line it affects.
8. **Change log** — what changed since the last version and why.

Each output must label figures as one of: **Confirmed fact** (sourced, verified by analyst), **Assumption** (reasoned estimate, source stated), **Unresolved** (placeholder awaiting information). Unresolved items are shown in red in the model and listed at the top of any memo.

---

## 7. Guardrails

- Never present a single-point valuation. Always a range with the method and case stated.
- Never embed synergies in the stand-alone forecast or in the base-case DCF.
- Never accept a management forecast as the base case without stating what was haircut and what was not.
- Never hard-code a WACC, hurdle rate, exit multiple or premium that the client has not supplied or that cannot be traced to the peer / precedent set.
- Never let terminal value exceed ~75 % of EV without flagging it in the output.
- Do not change the approved template structure; add tabs, do not rearrange.
- Flag — do not resolve — tax structuring, purchase-price allocation, accounting policy and legal questions; route them to specialists through Due_Diligence_Skills.
- All figures in the output are the responsibility of the verifying analyst, not the AI; say so on the cover.

---

## 8. Inputs still needed from the client before a first model run

- Return hurdle (IRR or ROIC) and target leverage ceiling.
- The client's cost of debt, available cash and preferred funding mix.
- Proposed price or price range, and deal structure (asset / share, earn-out, escrow).
- Synergy hypotheses and integration budget, if any.
- Approved Excel / PowerPoint templates and reporting currency.
