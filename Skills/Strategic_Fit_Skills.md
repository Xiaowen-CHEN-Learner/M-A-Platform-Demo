---
name: Strategic_Fit_Skills
description: Assess whether the EV target supports the client's objectives, capabilities, customers, products and geographic coverage; evaluate integration feasibility, management capacity and alternatives to acquisition; and support a proceed / renegotiate / walk-away recommendation with explicit conditions and integration priorities. Use after Due_Diligence_Skills and Financial_Modelling_Skills have produced verified inputs, and before Reporting_Skills converts findings into the investment committee memo.
---

# Strategic_Fit_Skills

Part of **M&A_support_AI** (skill 6 of 7). Position in the workflow:

```
Data_processing → EV_Industry → Competitor → Due_Diligence → Financial_Modelling → [Strategic_Fit] → Reporting
```

**Operating rule for every output:** AI prepares the analysis, analysts verify the evidence and calculations, and the client makes the acquisition decision. Every statement must be labelled **Confirmed fact**, **Assumption**, or **Unresolved question**, with a source reference.

---

## 1. Function

Determine whether the target is the *right* business for the client to acquire, and whether the benefits the client expects are realistically achievable, by testing the deal against five dimensions:

| Dimension | Core question | Primary inputs |
|---|---|---|
| **Strategic objectives** | Which of the client's stated goals does this acquisition serve, and how directly? | The client's strategy documents, board/IC mandate, client sponsor briefing notes |
| **Capability fit** | What does the target bring that the client lacks (technology, IP, talent, manufacturing, certifications, supply relationships)? | Due_Diligence outputs, EV_Industry value-chain map, Competitor benchmarks |
| **Customer & product fit** | Do customers, channels and products overlap, complement or conflict? | Target customer list, contracts, backlog; the client customer base |
| **Geographic fit** | Does the target's footprint extend or duplicate the client's coverage? Any regulatory, tariff or localization implications? | EV_Industry regulation/supply-chain scenarios |
| **Integration feasibility** | Can the client absorb the target without damaging either business? | Org charts, systems, culture indicators, management capacity, integration cost estimates from Financial_Modelling |

---

## 2. Procedure

### Step 1 — Restate the investment thesis as testable claims
Convert the client's rationale into 3–7 specific, falsifiable statements (e.g., "Target's battery-management software reduces the client's time-to-market by ~X months"). Each claim must map to a measurable outcome and a named evidence source. Reject vague claims ("strategic synergy") until rewritten.

### Step 2 — Build the fit matrix
For each dimension in §1, score fit on a 1–5 scale with a one-line justification and evidence reference. Flag any dimension scored ≤2 as a **thesis risk** requiring explanation in the recommendation.

### Step 3 — Trace benefits to the financial model
Link every claimed benefit to a line in the Financial_Modelling output (revenue synergy, cost synergy, capex avoidance, risk reduction). Benefits with no model line are **unquantified assumptions** and must be stated as such. Compare the probability-weighted benefit against the acquisition premium being paid.

### Step 4 — Assess integration feasibility
Evaluate:
- **Management capacity** — does the client have leaders available to run integration without starving the core business?
- **Retention risk** — key people, customers and suppliers who could leave on change of control (cross-reference Due_Diligence contract review).
- **Operational integration** — systems, plants, supply chain, quality/certification regimes.
- **Cultural and governance fit** — decision-making style, founder dependence, reporting discipline.
- **Timeline and cost** — integration budget vs. Financial_Modelling estimate; identify the point at which integration cost erodes the deal's return.

### Step 5 — Evaluate alternatives
Compare acquisition against at least three alternatives, each with rough cost, time and risk:
1. Build the capability internally.
2. Partner, license or form a joint venture.
3. Acquire a different target (draw candidates from Competitor_Skills).
4. Minority investment or staged acquisition with earn-out.
5. Do nothing.

State explicitly why acquisition dominates (or does not).

### Step 6 — Formulate the recommendation
Produce one of three outcomes, each with conditions:
- **Proceed** — thesis supported; list closing conditions and integration priorities.
- **Renegotiate** — thesis supported but price, structure or terms do not; specify the required change (price ceiling, earn-out, indemnity, retention package).
- **Walk away** — thesis not supported or risks unmanageable; state what would have to change to revisit.

---

## 3. Required output structure

Every Strategic_Fit output must contain the following sections in order:

1. **Executive summary** (≤150 words): recommendation, headline fit score, top 3 reasons, top 3 risks.
2. **Investment thesis — claims and evidence table**
   | # | Claim | Measurable outcome | Evidence | Status (Confirmed / Assumption / Unresolved) |
3. **Fit matrix** (five dimensions, score 1–5, justification, source).
4. **Benefit-to-model traceability table** (benefit → model line → value → confidence).
5. **Integration feasibility assessment** with red flags and mitigations.
6. **Alternatives comparison table** (option, cost, time, risk, why rejected/preferred).
7. **Recommendation with conditions** (proceed / renegotiate / walk away) and **integration priorities** (first 100 days, first year).
8. **Open questions for management** — numbered, each tagged with the skill or specialist who should resolve it.
9. **Source and assumption log** — document references, dates, version.

---

## 4. Quality checks before handoff to Reporting_Skills

- [ ] No benefit is counted that is absent from the financial model, or it is clearly labelled unquantified.
- [ ] Every fit score cites a document, data table or management statement.
- [ ] Every alternative has a cost, time and risk estimate, not just a description.
- [ ] The recommendation names explicit conditions — not "subject to further diligence" without saying what.
- [ ] Facts, assumptions and unresolved questions are visually distinguished.
- [ ] Figures reconcile with Financial_Modelling and Due_Diligence outputs (same version number).
- [ ] Output has been reviewed by an analyst before it reaches the client.

---

## 5. Common failure modes to avoid

- **Thesis confirmation**: scoring fit to justify a decision already made. Counter by scoring the walk-away case with equal rigor.
- **Synergy double-counting**: the same benefit appearing as both revenue synergy and cost synergy.
- **Ignoring the base business**: integration drains attention from the client's existing operations; estimate the distraction cost.
- **Premium drift**: treating the premium as fixed rather than testing it against the quantified benefits.
- **Industry optimism**: adopting EV_Industry's optimistic scenario as the base case for fit without stating the downside case.
