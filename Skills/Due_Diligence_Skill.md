---
name: Due_Diligence_Skills
description: Financial, commercial and operational due diligence on an EV-sector acquisition target for the client. Use when reviewing a target's earnings quality, customer concentration, contracts, backlog, working capital, debt, cash, capex or operational capacity; when verifying seller claims (CIM, management presentation, data room); when maintaining the red-flag log or management question list; or when preparing diligence inputs for the financial model, valuation premium check and investment committee memo. Fourth of seven skills in M&A_support_AI (after Data_processing, EV_Industry, Competitor; before Financial_Modelling, Strategic_Fit, Reporting).
---

# Due_Diligence_Skills

## 1. Function
Review the target's earnings quality, customer concentration, contracts, backlog, working capital, debt, cash, capex and operational capacity. Flag legal, tax and technical matters for specialist review. Maintain a red-flag log and a management question list.

## 2. Purpose
Verify the seller's claims and identify risks, liabilities and information gaps before the client commits capital.

## 3. How it helps M&A
Supports adjustments to earnings (normalized EBITDA), purchase price (net debt and debt-like items, working-capital peg) and deal terms (reps, warranties, indemnities, escrows, earn-outs, closing conditions). Identifies issues requiring further investigation, contractual protection or resolution before closing.

## 4. Operating principles
1. **AI prepares, analysts verify, the client decides.** Every finding is a draft until an analyst has checked it against the source document.
2. **Three labels on every statement:** `[CONFIRMED]` (traced to a document in the data room), `[ASSUMPTION]` (reasonable inference, basis stated), `[OPEN]` (unresolved; goes to the management question list).
3. **Source reference on every number.** File name, page/tab, reporting period. No untraceable figures.
4. **Seller claims are hypotheses.** The CIM, management presentation and seller-prepared quality-of-earnings report are the starting point, not evidence.
5. **Materiality threshold.** Agree with the client before starting (suggested default: items > 2% of LTM revenue, > 5% of LTM EBITDA, or any item affecting net debt). Record it in the workpaper header.
6. **Never conclude on legal, tax or engineering matters.** Describe the issue, cite the document, route it to the specialist queue (Step 6).

## 5. Inputs
Take the standardized, reconciled dataset from `Data_processing_Skills`. Request anything missing through the information request list.

| Category | Typical documents |
|---|---|
| Financial | 3–5 years audited financials; monthly management accounts (LTM + 24 months); trial balances; audit management letters; budget vs. actual; bridge from management EBITDA to audited EBITDA |
| Commercial | Revenue by customer and year; top-20 customer contracts; pricing schedules; order book / backlog report; pipeline; churn and win/loss data; OEM nomination letters and long-term agreements |
| Operational | Plant list and capacity utilization; production records; scrap/yield rates; headcount by function; key supplier contracts (cells, modules, semiconductors, magnets, power electronics); maintenance logs |
| Debt & cash | Loan agreements and covenants; lease schedules; bank statements and 13-week cash flow; intercompany balances; guarantees; factoring and supply-chain finance arrangements |
| Capex | Capex register; committed vs. discretionary projects; grant/subsidy agreements and clawback terms |
| Legal / tax / technical (flag only) | Litigation list; regulatory correspondence; tax returns and audits; transfer-pricing files; IP register; homologation and certification files; warranty claims and recall history |

Benchmarks for every "is this normal?" judgement come from `EV_Industry_Skills` (demand, regulation, subsidy regime) and `Competitor_Skills` (peer margins, working-capital norms, capex intensity).

## 6. Workflow

### Step 0 — Scope and setup
- Confirm deal structure (share vs. asset), perimeter (entities/plants in scope) and valuation basis (cash-free/debt-free on normalized EBITDA × multiple, or DCF).
- Open three living workpapers: `Red_Flag_Log.xlsx`, `Management_Questions.xlsx`, `Information_Request_List.xlsx` (templates in Section 10).
- Set materiality and the diligence cut-off date.

### Step 1 — Quality of earnings (QoE)
Build the bridge **Reported EBITDA → Adjusted EBITDA → Run-rate EBITDA** for each of the last 3 years and LTM.

Checks:
- Revenue recognition vs. contract terms (point-in-time vs. over-time; tooling and NRE revenue; bill-and-hold; consignment stock at OEMs).
- Non-recurring items: restructuring, litigation, one-off grants, insurance recoveries, FX gains, asset-sale gains.
- Owner / related-party items: off-market rent, management fees, family salaries, intercompany pricing.
- Capitalized costs: R&D and development costs capitalized vs. expensed; software; tooling.
- Reserves and accruals: warranty, returns, inventory obsolescence, bad debt — look for releases boosting the current year.
- Regulatory credits and subsidies (ZEV credits, IRA 45X/30D-related benefits, EU/China purchase incentives): isolate as a separate line, assess durability — never bury in gross margin.
- Seller pro-forma adjustments (new contracts, cost savings): accept only with signed evidence; otherwise `[ASSUMPTION]` with a haircut.
- Cash conversion: Adjusted EBITDA less capex, ΔNWC, taxes and lease payments. A persistent gap between EBITDA and operating cash flow is a red flag in itself.

Output: QoE bridge table, each adjustment labeled and sourced.

### Step 2 — Revenue quality and customer concentration
- Revenue by customer, product/platform, geography and year (3 years + LTM). Compute top-1, top-5, top-10 share.
- Program lifecycle: for each major OEM platform record SOP, EOP, awarded vs. actual volumes, and whether the next-generation award is secured.
- Contract terms: annual price-downs, raw-material indexation, FX clauses, minimum volumes (check whether binding), termination for convenience, change-of-control, exclusivity, MFN, liquidated damages.
- Backlog: reconcile reported backlog to contracts; separate firm orders, nominated-but-unscheduled volumes and management "pipeline". Compute backlog coverage of the next 12–24 months' forecast revenue.
- Pricing pressure: realized price per unit over time vs. peer trend from `Competitor_Skills`.
- Customer health: credit ratings, DSO by customer, news of program cancellations.

Red-flag triggers: top customer > 25–30% of revenue; a key program ending within the forecast horizon without replacement; change-of-control consent needed from a customer > 10% of revenue; backlog defined inconsistently year to year.

### Step 3 — Working capital
- Monthly NWC for 24 months; derive the seasonally adjusted average and the proposed **NWC peg**.
- Receivables: aging, DSO trend, concentration, factoring (with recourse = debt-like), post-period credit notes.
- Inventory: DIO trend; raw material vs. WIP vs. finished goods; provision adequacy; battery cell ageing (cells degrade); consignment stock; inventory held at customers.
- Payables: DPO trend; stretched suppliers (> 60 days overdue); supply-chain finance programs (debt-like); deferred payments to tooling suppliers.
- Customer advances for tooling: usually debt-like until tooling is accepted.
- Window dressing: balance-sheet-date NWC vs. monthly average; large divergence suggests manipulation.

Output: NWC peg proposal with sensitivity (±1 month DSO/DIO/DPO impact on cash at close).

### Step 4 — Net debt and debt-like items
Build the **net debt schedule** at the latest balance-sheet date and projected to closing.

Financial debt: bank loans, bonds, shareholder loans, leases (agree IFRS 16 treatment with the client), accrued interest, derivative MTM, overdrafts.

Debt-like checklist (each a potential purchase-price deduction):
- Deferred / contingent consideration from prior acquisitions
- Declared but unpaid dividends, bonuses, transaction and change-of-control payments
- Unfunded pension and post-retirement obligations
- Deferred maintenance capex (below depreciation for > 2 years)
- Grant clawback exposure if conditions (jobs, location, volumes) are missed
- Overdue or disputed tax; uncertain tax positions
- Restructuring provisions and severance commitments
- Warranty and recall provisions below claim history
- Environmental remediation (solvent handling, NMP, lithium waste at battery plants)
- Customer-funded tooling not yet delivered
- Supplier take-or-pay commitments (cell supply agreements with minimum offtake)
- Litigation reserves and uninsured claims
- Covenants: current and forecast headroom, cross-default, change-of-control triggers forcing repayment

Cash: separate free cash from trapped cash (regulated entities, repatriation limits, minimum operating balances, restricted cash under grants).

Output: bridge from reported net debt to diligence-adjusted net debt, each line labeled and sourced.

### Step 5 — Capex and operational capacity
- Capex history: maintenance vs. growth, actual vs. budget, by plant; compare maintenance capex to depreciation and to peer capex intensity.
- Committed capex: signed POs, lines under construction, OEM-mandated expansions.
- Capacity: nameplate vs. demonstrated vs. forecast-required, by product line. Flag if the forecast assumes utilization above demonstrated peak.
- Quality and yield: scrap rates, PPM defects, OEM scorecards, IATF 16949 / ISO audits, open corrective actions.
- Supply chain: single-source components, cell supplier dependence, LTA expiry, raw-material exposure (lithium, nickel, cobalt, copper), geographic concentration, tariff and local-content exposure (IRA FEOC rules, EU battery regulation, China export controls).
- Technology: cell chemistry roadmap (LFP / NMC / solid-state), 400V vs. 800V architecture, software/OTA capability, dependence on licensed IP.
- People: key-person dependence, engineering headcount vs. program load, retention agreements, union agreements and expiry.
- Field performance: warranty claims per unit, battery degradation data, recalls, open safety investigations.

Output: capacity-vs-forecast reconciliation and a capex requirement estimate (base / optimistic / conservative) for `Financial_Modelling_Skills`.

### Step 6 — Specialist flags (route, do not conclude)
Maintain `Specialist_Queue` with three lanes:

| Lane | Typical items to flag | Routed to |
|---|---|---|
| Legal | Change-of-control clauses; pending litigation; IP ownership (employee/contractor inventions, university-licensed tech); product liability; connected-vehicle data privacy; export controls and sanctions; merger-control thresholds; FDI review (CFIUS / EU FDI) | Legal counsel |
| Tax | Transfer pricing; permanent-establishment risk; loss carry-forwards and change-of-ownership limits; VAT/sales tax on tooling; R&D credit claims; subsidy taxation; asset vs. share deal step-up; withholding on intercompany flows | Tax advisor |
| Technical / environmental | Battery safety certification (UN 38.3, UL 2580, ECE R100); homologation status; cybersecurity compliance (UNECE R155/R156); end-of-life and recycling obligations; environmental permits; hazardous materials | Technical / environmental advisor |

Each entry: description, source document, why it matters for value or terms, urgency (pre-signing / pre-closing / post-closing).

### Step 7 — Red-flag log and management questions
- Update `Red_Flag_Log.xlsx` continuously. Score severity (H/M/L) × likelihood (H/M/L); estimate value impact (EBITDA, net debt or NWC) where possible.
- Convert every `[OPEN]` item into a precise, numbered management question citing the prompting document. Group by topic for management sessions; record answers; close or escalate.
- Update `Information_Request_List.xlsx` for documents not yet provided; track days outstanding.

### Step 8 — Synthesis and handoff
Produce the **Due Diligence Findings Pack** (Section 9) and hand off:
- To `Financial_Modelling_Skills`: adjusted EBITDA (3 years + LTM), run-rate adjustments, NWC peg, diligence-adjusted net debt, capex requirements, revenue-at-risk by customer/program, synergy and integration-cost evidence.
- To `Strategic_Fit_Skills`: operational and people findings, capacity constraints, technology position, dependencies affecting integration.
- To `Reporting_Skills`: findings pack, red-flag log, specialist queue, open questions, change log.

## 7. EV-specific diligence focus
Beyond the generic checks, always test:
1. **Subsidy and credit dependence** — share of EBITDA from regulatory credits, purchase incentives or manufacturing credits, and the effect of a regime change within the forecast horizon (link to `EV_Industry_Skills` scenarios).
2. **Program concentration** — EV volumes ride on a few OEM platforms; delays or cancellations are the largest single revenue risk.
3. **Cell and raw-material supply** — contract terms, pass-through mechanisms, who bears price risk.
4. **Local-content and origin rules** — eligibility for IRA, EU or other incentives; tariff exposure.
5. **Warranty and battery degradation** — provisions vs. field data; residual-value guarantees.
6. **Technology obsolescence** — capex sunk into chemistries or architectures the roadmap is leaving behind.
7. **Cash burn** — many EV targets are pre-profit; test the 13-week cash flow, runway and funding assumed in the forecast.

## 8. Decision rules
- Any High-severity red flag with unquantified impact → the recommendation cannot be "proceed" until quantified or contractually protected.
- Diligence-adjusted EBITDA more than 15% below seller's adjusted EBITDA → flag for price renegotiation in the `Financial_Modelling_Skills` premium check.
- Diligence-adjusted net debt materially above seller's figure → purchase-price mechanism (locked box vs. completion accounts) becomes a deal-term recommendation.
- Unresolved `[OPEN]` items at the end of diligence → list as closing conditions, specific indemnities or escrow candidates.

## 9. Output structure — Due Diligence Findings Pack
1. **Executive summary** (1 page): overall assessment; top 5 findings; value-impact table (EBITDA / net debt / NWC / capex); recommendation input (proceed / renegotiate / walk away, with conditions).
2. **Quality of earnings bridge** (table).
3. **Revenue and customer analysis** (concentration table, program lifecycle table, backlog reconciliation).
4. **Working capital** (24-month trend, peg proposal, sensitivity).
5. **Net debt and debt-like items** (bridge).
6. **Capex and operations** (capacity reconciliation, capex requirement, supply-chain risk table).
7. **Red-flag register** (full log, sorted by severity).
8. **Specialist queue** (legal / tax / technical).
9. **Open management questions and information requests.**
10. **Appendix:** source index, assumptions register, change log, materiality and cut-off statement.

Every table carries a CONFIRMED / ASSUMPTION / OPEN column and a source column.

## 10. Workpaper templates

**Red_Flag_Log.xlsx** — ID · Date raised · Area (QoE / Revenue / NWC / Debt / Capex / Ops / Legal / Tax / Technical) · Finding · Source (file, page, period) · Label (CONFIRMED / ASSUMPTION / OPEN) · Severity (H/M/L) · Likelihood (H/M/L) · Value impact (metric, amount, currency) · Proposed treatment (price / terms / condition / indemnity / escrow / walk-away trigger) · Owner · Status (Open / Closed / Escalated) · Resolution note.

**Management_Questions.xlsx** — Q# · Topic · Question · Prompting document · Related red-flag ID · Asked date · Answered by · Answer summary · Follow-up required · Status.

**Information_Request_List.xlsx** — IRL# · Document requested · Purpose · Priority · Requested date · Received date · Days outstanding · Data-room reference · Reviewer.

## 11. Quality checklist before handoff
- [ ] Every number has a source reference and period.
- [ ] Every finding carries exactly one of CONFIRMED / ASSUMPTION / OPEN.
- [ ] QoE bridge reconciles to audited EBITDA.
- [ ] Net debt bridge reconciles to the balance sheet.
- [ ] NWC peg based on ≥ 12 monthly data points.
- [ ] No legal, tax or technical conclusions — flags only, routed to specialists.
- [ ] Severity and value impact completed for all High red flags.
- [ ] Handoff files to Financial_Modelling, Strategic_Fit and Reporting named and versioned.
- [ ] Analyst sign-off recorded; the client's decision rights preserved.
