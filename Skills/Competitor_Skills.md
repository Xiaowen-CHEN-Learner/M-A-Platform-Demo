---
name: Competitor_Skills
description: Identify the target's relevant competitors and comparable acquisitions; benchmark products, customers, positioning, growth, margins and valuation multiples; explain gaps between peers and the target; test whether the proposed price and premium are supported by comparable evidence. Use after Data_processing_Skills has produced a clean target dataset and alongside EV_Industry_Skills; outputs feed Financial_Modelling_Skills, Strategic_Fit_Skills and Reporting_Skills.
---

# Competitor_Skills — Competitor & Comparable-Transaction Analysis

Part of **M&A_support_AI** (skill 3 of 7). Supports the client's evaluation of an EV-industry acquisition target.

**Operating rule for every output:** AI prepares the analysis, analysts verify the evidence and calculations, the client makes the decision. Every figure is tagged as **Confirmed fact**, **Assumption** or **Unresolved question**, with a source reference.

---

## 1. Purpose

Establish objective benchmarks for the target's performance, competitive position and valuation so the deal team can answer three questions:

1. **Where does the target stand** against the companies it actually competes with (products, customers, scale, growth, margins, technology, cost position)?
2. **What is the target worth** relative to listed peers (trading comparables) and recently acquired peers (precedent transactions)?
3. **Is the proposed price and acquisition premium supported** by comparable evidence, and are there better alternative targets?

## 2. When to use

- After `Data_processing_Skills` has delivered a standardized, reconciled target dataset (same currency, units, fiscal periods).
- In parallel with `EV_Industry_Skills` (industry scenarios define which peers and which multiples matter).
- Before `Financial_Modelling_Skills` runs trading-comps and precedent-transaction valuation — this skill supplies the peer set, the multiples and the adjustments.
- Re-run whenever the seller revises its numbers, a new comparable deal is announced, or the deal price changes.

## 3. Inputs

| Input | Source | Required? |
|---|---|---|
| Target financials (3–5 yrs historical, LTM, management forecast), KPIs, product list, customer list, geography, capacity | Data_processing_Skills output | Yes |
| Proposed price, premium, deal structure (cash/stock, earn-outs), announcement date if public | The client / deal team | Yes |
| Target's EV segment, position in value chain, industry scenarios | EV_Industry_Skills | Yes |
| Buyer (the client) profile: segments, customers, geography, capabilities | Strategic_Fit_Skills / the client | Recommended |
| Peer filings (10-K/20-F/annual reports), investor presentations, earnings transcripts, press releases | Public sources | Yes |
| Comparable-deal data (announcements, 8-K/merger proxies, press releases, deal databases if licensed) | Public sources / data vendors | Yes |
| Market data (share prices, shares outstanding, net debt, consensus estimates) | Market data provider | Yes |

If any required input is missing, log it under **Information requests** (Section 9) and proceed with clearly labelled assumptions rather than stopping.

## 4. Workflow

### Step 1 — Define the competitive frame
1. Classify the target precisely: EV segment (passenger, commercial, 2/3-wheeler, bus, off-highway), value-chain layer (OEM, battery cell/pack, powertrain/e-motor, power electronics, charging hardware/software/network, materials, software/telematics, services), geography, and go-to-market model (B2B/B2C, OEM-captive, aftermarket).
2. State **what the target actually sells and to whom** in one paragraph. Peers are chosen against this, not against the seller's own description.
3. Record the classification as the basis for all peer screening.

### Step 2 — Build the peer set
Produce three tiers, each with inclusion rationale:

| Tier | Definition | Typical size |
|---|---|---|
| **Core peers** | Same product category, same value-chain layer, overlapping customers/geography, broadly similar scale or business model | 4–8 |
| **Extended peers** | Same value-chain layer but different segment/geography, or same segment but different layer; useful for valuation range and technology comparison | 5–10 |
| **Reference points** | Large diversified players or segment leaders not comparable in scale, used only for strategic context (e.g., where the industry is heading) | 2–5 |

Also list **candidates excluded** and why (prevents cherry-picking challenges later). Note whether each peer is listed or private; private peers can be benchmarked operationally but not on trading multiples.

### Step 3 — Qualitative benchmarking
For target and each core peer, build a comparison on:
- **Products & technology** — product range, chemistry/architecture (e.g., LFP vs NMC, 400V vs 800V, AC vs DC fast charge), IP/patents, R&D intensity, certification status, product roadmap.
- **Customers & channels** — top customers and concentration, OEM programs won/lost, contract duration, backlog or order book, dependence on subsidies/tenders.
- **Market positioning** — price tier, share in addressable segment, differentiation claim, brand/reputation, geographic coverage.
- **Operations & cost drivers** — capacity, utilization, vertical integration, localization of supply chain, exposure to tariffs/export controls, unit cost trajectory.
- **Management & ownership** — founder-led vs professional, strategic shareholders, prior M&A history.

Output: a **competitive positioning matrix** and a short written assessment of the target's relative strengths and weaknesses (max 1 page). Mark each judgment as fact- or assumption-based.

### Step 4 — Quantitative benchmarking
Compute for target and peers (LTM, last fiscal year, 3-yr CAGR, and NTM where estimates exist):

| Category | Metrics |
|---|---|
| Scale | Revenue, units/GWh/charge points delivered, headcount, installed capacity |
| Growth | Revenue growth, volume growth, backlog growth |
| Profitability | Gross margin, EBITDA margin, EBIT margin, net margin; adjusted for one-offs with adjustments listed |
| Efficiency | Revenue per employee, capex/revenue, R&D/revenue, SG&A/revenue, asset turnover |
| Cash & balance sheet | FCF margin, cash conversion, net debt/EBITDA, net working capital days |
| Returns | ROIC, ROE |
| Segment-specific KPIs | e.g., $/kWh, energy density, charger utilization %, software ARR, warranty cost % |

Rules:
- Use the same definitions across all companies; document every normalization (fiscal-year alignment, currency, IFRS/GAAP differences, lease treatment, SBC).
- Show target vs. peer **median, 25th and 75th percentile**, and target's rank.
- Flag any peer figure that could not be reconciled to a primary filing.

### Step 5 — Trading comparables
1. Compute enterprise value for each listed peer: market cap + net debt + minorities + preferred – non-operating assets, as of a stated pricing date.
2. Compute multiples: EV/Revenue, EV/EBITDA, EV/EBIT, P/E, and segment-appropriate alternatives (EV/GWh capacity, EV/charge point, EV/backlog, EV/ARR) for LTM and NTM.
3. Treat negative or near-zero EBITDA peers explicitly (common in EV): exclude from EBITDA multiples, keep for revenue/capacity multiples, and say so.
4. Produce the range (low / 25th / median / 75th / high) and explain which part of the range the target deserves and why (growth, margin, risk, size discount, liquidity discount for private target).

### Step 6 — Precedent transactions
1. Screen deals in the last 3–5 years in the same value-chain layer and segment; include cross-border deals and minority/strategic stakes only if clearly labelled.
2. For each deal capture: announcement date, acquirer, target, deal value, EV, LTM revenue/EBITDA, implied multiples, **premium to undisturbed price** (listed targets), payment mix, strategic rationale, synergies claimed, outcome if known (closed, terminated, write-down).
3. Separate strategic from financial buyers; note control premiums versus minority stakes.
4. Produce the implied multiple range and the **premium range**, with the most relevant 3–5 deals highlighted and justified.

### Step 7 — Premium and price test
1. Translate the proposed price into implied multiples on the target's reported and adjusted figures.
2. Place those multiples against the trading-comps range (Step 5) and precedent range (Step 6).
3. Compare the proposed premium to the precedent premium range and to the synergy case supplied by `Financial_Modelling_Skills` / `Strategic_Fit_Skills` (premium should not exceed the buyer's share of achievable synergies).
4. Conclude in one of three categories: **supported by comparables / at the high end — needs justification / not supported by comparables**, with the specific evidence behind the call.

### Step 8 — Alternative targets
Identify 3–5 alternative acquisition candidates (from the peer screen or adjacent layers) that could meet the same strategic objective. For each: fit with the client's objective, indicative size/valuation, availability (ownership, recent fundraising, distress signals), and why it may be better or worse than the current target. Hand to `Strategic_Fit_Skills`.

## 5. Data sources (priority order)
1. Primary filings: 10-K/10-Q/20-F, annual reports, prospectuses, merger proxies, 8-Ks.
2. Company investor presentations, earnings transcripts, press releases.
3. Market data and consensus from the team's licensed provider (state which).
4. Industry bodies and regulators (e.g., IEA, ACEA, CAAM, DOE/AFDC, EU/US tariff and incentive rules) — mainly via `EV_Industry_Skills`.
5. Reputable trade press and sell-side research, used for context only and never as the sole source of a number.

Never use a figure whose source cannot be cited. Record source, date retrieved and page/slide reference for every data point.

## 6. Mandatory output structure

1. **Executive summary** (½ page): target's competitive position in three bullets; valuation verdict; premium verdict; top 3 open questions.
2. **Peer-set definition table** (core / extended / reference / excluded with rationale).
3. **Competitive positioning matrix** (qualitative, Step 3).
4. **Operating benchmark table** (Step 4) with target rank vs. quartiles.
5. **Trading comparables table** (Step 5) with pricing date.
6. **Precedent transactions table** (Step 6) with premium column.
7. **Price & premium test** (Step 7): implied multiples vs. ranges, football-field style summary.
8. **Alternative targets table** (Step 8).
9. **Facts / Assumptions / Unresolved questions register** — every material item classified.
10. **Information requests** to seller or the client.
11. **Source log and change log** (date, what changed, why) for `Reporting_Skills`.

Tables are delivered in the approved Excel template; narrative in the diligence-report format maintained by `Reporting_Skills`.

## 7. Quality checks before release
- [ ] Every peer and deal has a stated inclusion rationale; excluded candidates listed.
- [ ] All multiples recomputed from primary data, not copied from a third-party table.
- [ ] Pricing date, currency and fiscal alignment stated on every table.
- [ ] Negative-EBITDA and outlier handling disclosed.
- [ ] Target figures match the `Data_processing_Skills` dataset (no silent overrides).
- [ ] Each conclusion is traceable to a table row.
- [ ] Facts, assumptions and open questions are separated; no assumption presented as fact.
- [ ] Analyst sign-off recorded before handing to Reporting_Skills.

## 8. Known pitfalls in EV comparables
- Many EV peers are loss-making or pre-revenue; EBITDA multiples can be meaningless — lead with revenue, capacity or backlog multiples and say why.
- Multiples compressed sharply after 2021–22; deals from the SPAC era inflate precedent ranges — show with/without those deals.
- Chinese, European and US peers trade on different policy and subsidy regimes; compare within region before across regions.
- OEM-captive suppliers and merchant suppliers have different margin profiles; do not mix without a flag.
- Capacity announced ≠ capacity operating; use commissioned/utilized capacity for benchmarks.
- Beware of circular evidence: the seller's CIM peer list is an input to check, not the peer set.

## 9. Hand-offs
| To | What this skill delivers |
|---|---|
| Financial_Modelling_Skills | Peer set, normalized multiples, precedent ranges, premium range, benchmark margins for forecast sanity checks |
| Strategic_Fit_Skills | Competitive positioning, alternative targets, where the target is weaker than peers |
| Due_Diligence_Skills | Customer concentration, backlog and margin anomalies vs. peers to probe with management |
| Reporting_Skills | All tables, source log, facts/assumptions/open-questions register, change log |
