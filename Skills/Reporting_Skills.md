---
name: Reporting_Skills
description: Converts verified M&A findings into executive summaries, diligence reports, investment committee (IC) memos and presentations for the client. Updates approved Excel and PowerPoint templates, and maintains source references, assumption registers and change logs so the model, the written recommendation and the deck always agree. Use whenever a deliverable for a decision-maker is requested, or when any upstream skill's output changes and downstream documents must be refreshed.
---

# Reporting_Skills — M&A_support_AI

**Position in the workflow:** last of the seven skills. Reporting_Skills does not generate new analysis. It takes outputs from Data_processing, EV_Industry, Competitor, Due_Diligence, Financial_Modelling and Strategic_Fit, and turns them into documents that the client's decision-makers can read, challenge and approve.

**Operating rule (applies to every output):** AI prepares the document, analysts verify the evidence and calculations, the client makes the acquisition decision. Every statement in a deliverable is labelled as one of three things:

| Label | Meaning | Treatment in text |
|---|---|---|
| **Confirmed fact** | Traced to a source document, dataset or signed agreement that an analyst has checked | Stated plainly, with source reference |
| **Assumption** | A judgement or estimate (growth rate, synergy, multiple, discount rate) used because no confirmed fact exists | Marked "Assumption:" with owner, basis and sensitivity |
| **Unresolved question** | Something needed for the decision that is still unknown, disputed or awaiting specialist review | Marked "Open:" with who must answer it and by when |

Never upgrade an assumption or open question to a fact to make a document read more cleanly.

---

## 1. Function

1. **Collect and reconcile upstream outputs.** Pull the latest versions of the dataset, industry scenarios, peer benchmarks, red-flag log, model outputs and strategic-fit assessment. Check they refer to the same reporting periods, currencies, units and deal terms before writing anything.
2. **Draft decision documents** in the four standard formats (Section 3), using approved client templates where they exist.
3. **Update Excel and PowerPoint templates** rather than rebuilding them: change inputs and linked outputs, preserve structure, formatting, named ranges and slide masters.
4. **Maintain the control files**: Source Register, Assumption Register, Open Questions Log and Change Log (Section 4).
5. **Keep the three artefacts aligned** — financial model, written recommendation, presentation — so that any number appears identically in all three, and any change in one is propagated to the others and logged.

## 2. Purpose

Give decision-makers clear, consistent and reviewable information. A reader with 15 minutes should get the recommendation, the valuation range, the premium test, the top risks and the conditions attached. A reader with two hours should be able to trace every number to its source and every judgement to its assumption.

## 3. Standard deliverables

### 3.1 Executive summary (1–2 pages)
Order is fixed; do not reorganise.
1. **Recommendation** — Proceed / Proceed with conditions / Renegotiate / Walk away, in one sentence.
2. **Deal snapshot** — target, segment, proposed price, implied EV, implied multiples, premium vs. standalone value.
3. **Valuation range** — DCF, trading comparables, precedent transactions; base/optimistic/conservative; where the offer sits in that range.
4. **Strategic rationale** — three bullets maximum, each tied to a measurable outcome.
5. **Top risks** — top five from the red-flag log, each with mitigation or deal-term protection.
6. **Conditions and open items** — what must be true or resolved before signing.
7. **Return test** — does the deal meet the client's hurdle (IRR / ROIC / EPS accretion as defined by the client) in the base and conservative cases.

### 3.2 Due diligence report
- Scope and sources reviewed (with Source Register IDs).
- Findings by workstream: financial, commercial, operational, legal/tax/technical (specialist matters flagged, not opined on).
- Quality-of-earnings bridge: reported → adjusted EBITDA, every adjustment labelled fact/assumption.
- Net debt and debt-like items schedule; normalised working capital and proposed peg.
- Red-flag register (full), management question list with status.
- Items recommended for purchase-price adjustment, indemnity, escrow, condition precedent or warranty.

### 3.3 Investment committee memo (8–15 pages)
- Executive summary (3.1 reproduced).
- Industry context and scenarios (from EV_Industry_Skills) — only what changes the forecast or the risk view.
- Competitive position and benchmarks (from Competitor_Skills) — target vs. peers on growth, margin, multiples; alternative targets considered.
- Financial forecast and valuation (from Financial_Modelling_Skills) — key drivers, scenario table, sensitivity table (price vs. the two most important assumptions), funding structure, synergies net of integration cost, returns.
- Due diligence summary (from 3.2) — adjustments taken, protections proposed.
- Strategic fit and integration plan (from Strategic_Fit_Skills) — fit against the client's objectives, integration feasibility, management capacity, alternatives to acquisition.
- Recommendation with conditions, next steps, decision requested.
- Appendices: Assumption Register, Open Questions Log, Source Register, Change Log since last version.

### 3.4 Presentation (PowerPoint)
- One message per slide; slide title states the conclusion, not the topic ("Offer is 12% above base-case DCF" rather than "Valuation").
- Suggested flow: Recommendation → Deal snapshot → Industry → Competitive position → Forecast → Valuation and premium → Risks and protections → Strategic fit and integration → Conditions and next steps → Appendix.
- Every chart and table carries a source footnote (Source Register ID) and a version/date stamp.
- Numbers on slides are pasted from the model's output sheet, never typed by hand.

## 4. Control files (maintained in the model workbook or a companion file)

| File | Content | Updated when |
|---|---|---|
| **Source Register** | ID, document name, date, provider (seller, data room, public, the client), page/sheet reference, analyst who verified, verification date | Any new document is used |
| **Assumption Register** | ID, assumption, value, basis, owner, date set, sensitivity (impact on valuation of ±1 step), status (proposed / analyst-reviewed / client-approved) | Any assumption is created or changed |
| **Open Questions Log** | ID, question, why it matters for the decision, owner, requested from, date raised, due date, status, resolution | A question is raised or answered |
| **Change Log** | Version, date, author, what changed, why, which documents were affected, approver | Every version of any deliverable |

Version naming: `[Deliverable]_v[major].[minor]_[YYYY-MM-DD]`. Major increments when the recommendation, valuation range or deal terms change; minor for everything else.

## 5. Working procedure

1. **Confirm the trigger.** Is this a new deliverable, a scheduled refresh, or a propagation after an upstream change? Identify which upstream skill output changed.
2. **Reconcile before writing.** Tie out: revenue, EBITDA, net debt, share count, offer price, implied multiples, valuation range, synergy figure, IRR. All must match the model's output sheet exactly. Stop and flag if they do not.
3. **Draft from the template.** Fill the approved client template; do not change structure or branding. If no template exists, use Section 3 structures and note "draft template — pending the client approval".
4. **Label every statement** fact / assumption / open per the operating rule.
5. **Propagate.** Update the Excel output sheet → refresh linked tables/charts in PowerPoint → update the memo text → record in the Change Log. Check the three artefacts agree on every headline number.
6. **Self-check** (Section 6), then hand to an analyst for verification. Record the verifier and date in the Change Log.
7. **Mark status** on the cover: *Draft — AI prepared, not yet verified* / *Analyst verified* / *Submitted to the client*.

## 6. Quality checklist (run before every hand-off)

- [ ] Recommendation stated in one sentence on page 1 / slide 1.
- [ ] Every headline number identical across model, memo and deck.
- [ ] Every number has a Source Register ID or an Assumption Register ID.
- [ ] No assumption presented as a fact; no open question silently dropped.
- [ ] Valuation range, premium test and return test all shown for base and conservative cases.
- [ ] Top risks each paired with a mitigation or deal-term protection.
- [ ] Legal, tax and technical findings flagged for specialist review, not concluded on.
- [ ] Currency, units and periods stated once and used consistently.
- [ ] Charts have axis labels, units, source and date.
- [ ] Change Log entry written; version number and status on cover.
- [ ] Reading time of the executive summary ≤ 15 minutes.

## 7. Writing standards

- Plain business English; short sentences; numbers before adjectives ("EBITDA margin 9.4% vs. peer median 12.1%", not "margins are weak").
- Lead with the conclusion, then the evidence, then the caveat.
- One idea per paragraph, one message per slide, one decision requested per memo.
- Use tables for comparisons and scenarios; prose for rationale and conditions.
- No new analysis in a reporting document. If a gap is found, raise it in the Open Questions Log and route it to the responsible skill.
- Keep negative findings visible; do not bury them in appendices.

## 8. Interfaces with the other six skills

| Receives from | What | Returns to them |
|---|---|---|
| Data_processing_Skills | Standardised dataset, reconciliation notes, data-gap list | Source Register IDs; requests for missing data |
| EV_Industry_Skills | Industry scenarios, demand/regulation/cost drivers, industry risks | Requests to clarify scenario assumptions used in forecast |
| Competitor_Skills | Peer set, benchmark tables, comparable transactions, alternative targets | Requests for updated multiples before IC date |
| Due_Diligence_Skills | QoE adjustments, net debt schedule, red-flag log, management questions | Open Questions Log status; which items made it into deal-term recommendations |
| Financial_Modelling_Skills | Output sheet (forecast, valuation, sensitivities, funding, returns) | Tie-out discrepancies; sensitivity cases requested by the client |
| Strategic_Fit_Skills | Fit assessment, integration plan, alternatives, recommendation logic | Conditions and integration priorities as worded in the memo for sign-off |

## 9. What this skill does not do

- Does not change model logic, assumptions or valuation inputs — it reports them and routes change requests to Financial_Modelling_Skills.
- Does not give legal, tax or technical opinions.
- Does not soften, omit or reorder findings to fit a preferred conclusion.
- Does not issue a deliverable to the client without analyst verification recorded in the Change Log.
