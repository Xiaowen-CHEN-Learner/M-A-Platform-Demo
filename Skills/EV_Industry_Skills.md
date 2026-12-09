---
name: "ev-industry-skills"
description: >
  A structured, repeatable methodology for researching the electric-vehicle
  (EV) industry segment, geography and value-chain position of an acquisition
  target. Assesses demand, technology, regulation, supply chains and cost
  drivers, and converts them into industry scenarios that test the acquisition
  thesis and feed the revenue forecast, investment requirements and risk register.
  Part of the M&A_support_AI skill set for the client
version: 1.0
plan_reference: "M&A_support_AI_Plan.md — EV_Industry_Skills"
---

# EV Industry Skills: Market Context for an EV Acquisition

## 1. Trigger Phrases

Activate this skill when the user's request resembles any of the following:

1. "Research the EV industry / segment that [Target] operates in."
2. "What is driving demand for [EV product category] in [region] over the next 5 years?"
3. "Where does [Target] sit in the EV value chain, and who depends on it?"
4. "Which regulations, subsidies or tariffs affect [Target]'s market?"
5. "Build base / optimistic / conservative industry scenarios for the M&A model."
6. "Does the industry outlook support the acquisition thesis?"

---

## 2. Role in the M&A Process

| Dimension | Content |
|---|---|
| **Function** | Research the target's EV segment, geography and position in the value chain. Assess demand, technology, regulation, supply chains and cost drivers. Develop industry scenarios. |
| **Purpose** | Understand the market conditions influencing the target's growth and competitiveness. |
| **How it helps M&A** | Tests whether the acquisition thesis is supported by industry conditions. Provides evidence for revenue forecasts, investment requirements and industry risks. |

**Inputs from other skills**
- `Data_processing_Skills`: standardized target financials (revenue by product / geography / customer, unit volumes, ASPs, gross margin, capex).
- Buyer's stated acquisition thesis (from `Strategic_Fit_Skills` or the deal team).

**Outputs to other skills**
- `Financial_Modelling_Skills`: market-size and growth assumptions, price/cost trajectories, scenario parameters.
- `Competitor_Skills`: segment definition, peer universe boundaries, demand/regulatory context for benchmarking.
- `Due_Diligence_Skills`: industry risks to verify at the target level (customer dependency, technology obsolescence, regulatory exposure).
- `Strategic_Fit_Skills`: evidence for or against the thesis; alternative positions in the value chain.
- `Reporting_Skills`: Industry section of the diligence report and IC memo, with sources and assumptions.

---

## 3. Philosophy — The Three Judgment Anchors

### Anchor 1: The Target Is a Point on a Map, Not the Map
"The EV industry" is not an analyzable unit. Growth, margins and risks differ sharply between passenger BEVs, commercial vehicles, two-wheelers, battery cells, battery materials, charging infrastructure, power electronics, software, and services. Before researching anything, pin the target to **one or more specific cells** of the segment × geography × value-chain grid. Every subsequent finding must be stated at the level of that cell, not the industry as a whole. Headline statistics ("global EV sales grew X%") are context, never evidence.

### Anchor 2: Policy Is a Demand Driver, Not a Footnote
In most EV segments, a large share of demand and cost structure is set by regulation: purchase subsidies, fleet-emission standards, local-content rules, tariffs, critical-mineral sourcing rules, charging mandates and procurement requirements. These can change within one budget cycle. Treat every policy as having a **start date, an end or review date, and a political owner**, and ask explicitly: *what happens to the target's volumes and margins if this policy is withdrawn, tightened, or copied by a competitor jurisdiction?*

### Anchor 3: Separate What Is Known From What Is Believed
Industry research is dominated by forecasts from consultancies, banks, trade bodies and OEMs with their own incentives. Every number carried into the model must be tagged as one of:
- **Confirmed fact** — historical, from a primary or official source (government statistics, regulatory texts, company filings, registration data).
- **Assumption** — a forward-looking estimate, with its source, date, and the reasoning the team adopts it.
- **Unresolved question** — something the team could not establish and needs from management, a specialist, or further work.

The forensic question is: "**If this forecast is wrong by 30%, which part of the acquisition case breaks?**"

---

## 4. Procedure — The Six-Layer Industry Framework

Work through the layers in order. Layers 1–2 define scope; Layers 3–5 gather evidence; Layer 6 converts evidence into scenarios the model can use.

### Layer 1 — Segment, Geography and Value-Chain Mapping
*Sources: target's product list and revenue split (from Data_processing), company website, customer contracts, trade classifications*

- Define the target's **product segment(s)** (e.g., LFP cell manufacturing; DC fast-charging hardware; e-axle assemblies; fleet telematics).
- Define the **geographic markets** by revenue and by production location — these often differ and face different policies.
- Place the target on the **value chain**: upstream (minerals, refining), midstream (cells, packs, power electronics, motors, components), OEM (vehicle assembly), downstream (charging, energy services, fleet, aftermarket, recycling, software).
- Identify **who the target sells to** (OEM tier structure, fleet operators, utilities, consumers) and **who it buys from** (cell suppliers, semiconductor suppliers, raw materials).
- Record the share of revenue in each cell. Everything below is done per material cell.

**Output:** a one-page positioning map with revenue weights.

### Layer 2 — Market Size and Historical Growth
*Sources: national vehicle registration data, government statistics, trade associations, company filings of listed peers, regulator reports*

- Establish the **addressable market** for each cell in units and value, for the last 3–5 years, from primary data where possible.
- Reconstruct **historical growth** and separate volume growth from price/mix effects.
- Record **penetration** (EV share of total vehicle sales, charger density per EV, local content share, etc.) and compare against the policy targets in Layer 4.
- Compute the target's **implied market share** and its trend. A target growing slower than its cell is losing share; this must be reconciled with the seller's narrative.

### Layer 3 — Demand Drivers and Technology
*Sources: OEM product roadmaps, regulator and lab reports, patent databases, battery-chemistry and charging-standard announcements, consultancy reports (tagged as assumptions)*

**Demand**
- Total-cost-of-ownership versus the incumbent (ICE or competing EV solution), broken into purchase price, energy cost, maintenance and residual value.
- Consumer / fleet adoption constraints: charging access, range, grid capacity, financing availability.
- Customer concentration at the cell level: how many OEMs or fleets drive the segment, and what their own sourcing strategies are (vertical integration, dual-sourcing, in-house development).

**Technology**
- Identify the **dominant and emerging technologies** in the cell (e.g., battery chemistries LFP / NMC / sodium-ion / solid-state; 400V vs 800V architectures; charging standards and connectors; SiC power electronics; software-defined vehicle platforms).
- Assess the target's technology against the **substitution risk**: could a shift in chemistry, voltage, standard or OEM in-housing make the target's product obsolete or commoditized within the forecast horizon?
- Identify required **R&D and capex** to remain competitive; this feeds investment requirements in the model.

### Layer 4 — Regulation, Subsidies and Trade Policy
*Sources: official legal and regulatory texts, government budget documents, customs tariff schedules, regulator guidance, standards bodies*

For each geography the target sells into or produces in, build a **policy register** with the following columns:

| Policy | Jurisdiction | Mechanism (subsidy / mandate / tariff / standard / content rule) | Effect on target (demand, cost, eligibility) | Start date | End / review date | Status (in force / proposed / under review) | Source |

Cover at minimum: purchase incentives and their eligibility rules; fleet CO₂ / ZEV mandates; local-content and origin rules; import tariffs and anti-dumping duties on vehicles, cells and materials; critical-mineral sourcing rules; charging-infrastructure mandates and public funding; safety, recycling and battery-passport requirements; public-procurement rules.

Explicitly state **how much of the target's current revenue depends on policies that have an end date or are under review**. This is one of the most important numbers the skill produces.

### Layer 5 — Supply Chain and Cost Drivers
*Sources: commodity price series, supplier filings, trade data, target's bill-of-materials and supplier list (from Data_processing / Due_Diligence)*

- Map the **critical inputs** for the target's product (cells, cathode/anode materials, lithium, nickel, cobalt, graphite, rare earths, semiconductors, copper, aluminium) and their share of cost of goods sold.
- Record **price history and volatility** of each key input and the target's hedging / pass-through ability under its customer contracts.
- Assess **supplier concentration and geographic exposure** (single-source components, country-of-origin risk, tariff exposure, logistics).
- Identify the **cost curve** of the cell: where the target sits versus low-cost producers, and the trajectory of industry unit costs (learning rates, scale effects, overcapacity and price competition).
- Flag **capacity dynamics**: announced capacity additions versus demand, and the resulting pricing pressure, in each geography.

### Layer 6 — Industry Scenarios
*Sources: all prior layers*

Build three scenarios for each material cell. Each scenario must be defined by **explicit, numeric drivers** that `Financial_Modelling_Skills` can enter directly:

| Driver | Conservative | Base | Optimistic |
|---|---|---|---|
| Market volume growth (CAGR, by year) | | | |
| Average selling price trajectory | | | |
| Key input cost trajectory | | | |
| Policy status (which policies assumed in force / withdrawn) | | | |
| Technology shift (adoption rate of substitute) | | | |
| Target market share (hold / gain / lose) | | | |
| Required capex / R&D to stay competitive | | | |

Rules:
- The **Base** case must be the one the team can defend with cited evidence, not the midpoint of the other two.
- The **Conservative** case must include at least one policy withdrawal and one adverse technology or pricing event that is plausible within the forecast horizon.
- The **Optimistic** case must not assume both maximum demand and maximum pricing unless evidence supports both.
- State for each scenario which **assumptions in the seller's forecast** it contradicts.

---

## 5. Thesis Test

Close the analysis by answering, in one page:

1. Restate the **acquisition thesis** as a set of industry claims (e.g., "demand for X in region Y grows 20% p.a.; the target's technology remains the standard; policy support continues").
2. For each claim, state the **verdict**: Supported / Partly supported / Not supported / Unresolved — with the evidence and source.
3. List the **industry risks** that must be carried into the risk register, each with: probability (qualitative), impact on revenue or margin, early-warning indicator, and possible contractual or structural mitigation (earn-out, price adjustment, warranty).
4. State the **information gaps** to raise with management or specialists before proceeding.

---

## 6. Mandatory Output Structure

Every run of this skill must produce the following, in this order:

1. **Executive summary** (≤ 1 page): segment definition, market size and growth, the three or four facts that matter most for the deal, overall thesis verdict.
2. **Positioning map** (Layer 1).
3. **Market size and growth table** with sources (Layer 2).
4. **Demand and technology assessment** (Layer 3).
5. **Policy register** (Layer 4), including the share of revenue dependent on time-limited or under-review policies.
6. **Supply chain and cost-driver table** (Layer 5).
7. **Scenario table** with numeric drivers (Layer 6).
8. **Thesis test and industry risk list** (Section 5).
9. **Source list and assumption log**: every number tagged *Confirmed fact / Assumption / Unresolved question*, with source, date accessed and reason adopted.
10. **Change log**: what changed since the previous version and why.

---

## 7. Division of Responsibility

- **AI prepares**: research, data collection, policy register, scenario drafts, first-pass thesis test, source and assumption logs.
- **Analysts verify**: primary sources, calculations, scenario drivers, and that every forward-looking number is tagged as an assumption with a defensible rationale. Analysts decide which consultancy forecasts, if any, are adopted.
- **The client decides**: which scenario is the planning case and whether the industry evidence supports proceeding, renegotiating or walking away.

---

## 8. Quality Checks Before Hand-off

- [ ] Every finding is stated at the cell level (segment × geography × value-chain), not the industry level.
- [ ] Every number carried to the model has a source, a date and a Confirmed / Assumption / Unresolved tag.
- [ ] The policy register includes end and review dates and the revenue share exposed to them.
- [ ] Scenarios are defined by numeric drivers the model can use directly.
- [ ] The thesis test gives a verdict on each industry claim, not a general narrative.
- [ ] No source is older than the latest available data point without a stated reason.
- [ ] Conflicting sources are noted, not silently resolved.
