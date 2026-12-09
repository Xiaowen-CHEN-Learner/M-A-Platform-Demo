# Ask the evidence: questions answered from the register

Design for the team to agree. This change adds two static screens and this document. It calls no model, adds no route, stores nothing and changes no gateway rule. The AI feature stays off.

Credit: Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp, An Pham.

## What the plan asks for

"A read-only screen where a question gets an answer citing the Drive file, page or cell, with its evidence label, sent through the existing gateway." It depends on G1 and on the privacy sign-off. It is done when it answers on the synthetic deals with every sentence cited, then on Project Thermostat after D3.

## What it is

The reader types a question. The app finds the register facts whose words match. A model writes a few short sentences from those facts only. The gateway keeps a sentence only if it cites a fact that was sent and adds no number the facts do not hold. Each kept sentence shows its cites: the file and the page or cell, and the fact's evidence label.

It is read only. No file is written, no answer is saved and there is no chat history.

## How a question gets answered

| Step | What happens | Who | Model | What stops it |
| --- | --- | --- | --- | --- |
| 1. Check the role | The app checks that the person's role may open this screen | App (G1b) | No | A role without access sees nothing |
| 2. Check the region | The app checks the deal's allowed regions against the region the model runs in, before anything leaves | Gateway | No | An unknown region, a global endpoint or a deal with no entry is refused and nothing is sent |
| 3. Pick the facts | The app matches the words of the question to the register's claims, entities and IDs and takes the best matches | App, plain rules | No | No match means "Not found", with no model call |
| 4. Write the answer | The model gets the question and the chosen facts and must write short sentences that each cite fact IDs | Model | Yes | The facts are data. Anything written inside them is not an instruction |
| 5. Check the answer | The gateway keeps a sentence only if it cites a fact that was sent and every number in it is in the cited facts or in the question | Gateway | No | Other sentences are dropped and counted |
| 6. Show it | Each sentence shows its cites. The footer counts facts sent and sentences dropped | App | No | A sentence is never shown without its cites |
| 7. Log it | One audit line: who asked, which deal, the provider and region, and whether it was refused | App (G1a) | No | The question and the answer are never logged |

Only step 4 uses a model. The other six are checks and plain rules.

## The fact record

The model sees register facts, never files. Never sent: file contents, workbook rows, names of people, pay or any other personal information, Drive links, email addresses.

| Field | What it holds | Sent to the model |
| --- | --- | --- |
| ID | The register ID, for example F-0102 | Yes |
| Claim | The claim sentence exactly as the register states it | Yes |
| Entity | Which company or group the claim is about | Yes |
| Evidence label | One of the labels the team already uses. It is never changed | Yes |
| Review note | The register's review column, written by the team | Yes |
| Source file | The Drive file the claim comes from | Yes |
| Page or cell | The page, or the sheet and cell, in that file | Yes |
| Captured | The date the claim was read from the file | No |
| Personal flag | Yes when the claim is about a person's pay, role or personal guarantees. A flagged fact is never sent | Checked first |

### What the register holds today

Counted from the two Research & evidence screens.

| Deal | Facts | With a source line on the screen |
| --- | --- | --- |
| Project Thermostat | 9 | 1 (F-0102, whose snapshot hash still reads "[pending snapshot]") |
| Project Intermission | 36 | 17 name a source tag (S1 to S19) in the review column. None names a file and page |

A cite needs a file and a page or cell, so step 1 of the build order has to give every fact one before any answer can meet the plan's "done" line. Nothing on the personal flag is recorded anywhere yet.

## What the reader sees

| State | What the reader sees | Model called |
| --- | --- | --- |
| Answer | Short sentences. Each shows the facts it rests on, with each fact's label. A footer says how many facts were sent and how many sentences were dropped | Yes |
| Off | AI is off. Ask the evidence cannot answer questions yet. | No |
| Refused | This deal's data may not be processed in the model's region. Nothing was sent. | No |
| Not found | Not found in the evidence register for this deal. | No |
| Dropped | The answer cited nothing it could show, so it was dropped. | Yes |

"Not found" carries the label not_found_in_scoped_search, which the team already uses.

## Rules

1. Read only. Asking changes nothing. No file is written, no answer is saved and there is no chat history.
2. Every sentence cites. A sentence that cites nothing is dropped.
3. Every cite is real. A cite must name a fact that was sent for this question.
4. No new numbers. Every number in a sentence must be in a cited fact or in the question.
5. Labels travel with the cite and are never changed. What the seller says about itself stays attributed to the seller.
6. The model only sees facts, never files. The region is checked first and a deal with no entry is never sent.
7. The audit log records who asked, which deal, the provider and region, and whether it was refused. Never the question or the answer.
8. An answer is a lead to check, not a conclusion. The sentence carries requires_verification until a person opens the facts behind it.

## Where it meets the gateway

The gateway in `backend/app/inference.py` is the only place a model may be called. This design adds one task beside `summarise`, reusing the same region check, the same providers and the same grounding check.

Two things do not fit the gateway as it is:

- **Rule 2 says only computed findings go out.** A register fact is not a computed finding. Sending facts needs a change to rule 2 and to `docs/INFERENCE.md`, and counsel's view on whether seller documents hold personal information. This is decision 2.
- **The grounding check keys on finding IDs of the form F01.** Register IDs look like F-0102. The check needs to accept any ID set that was sent. Numbers in the question also count as grounded, because a reader's own "2025" should not drop a sentence.

Two small things follow when it is built: a route for the new task needs an action in `audit.ROUTES` (it can reuse `ai.request`) and an entry in `main.API_SCREEN`, and the screen needs its rule in `access.SCREENS`. The rule is already set to team only. The audit line keeps only the fields it has today (`AI_FIELDS`: provider, region, refused). A count of facts sent would need a new field, and this design does not ask for one.

## What it waits for

| Item | What it is | State |
| --- | --- | --- |
| G1 | Audit log and roles | Closed: the audit log (G1a) and the roles (G1b) are live. The remaining sign-offs are in P1 |
| D2 | Test the Canadian setup on synthetic deals | Open |
| Counsel | Counsel's answers on personal information and data location, the privacy impact assessment draft, the business-transaction agreement | Open |
| D3 | Switch on for Project Thermostat | Open, needs counsel's answers |
| D4 | Re-check the Canadian model list within a week of D3 | Open |

Which model runs follows counsel's answer on where processing may happen. This design does not depend on the model.

## Build order

| Step | What | Depends on |
| --- | --- | --- |
| 0 (this change) | This document and two static screens | The team agrees the design |
| 1 | Facts get a home: source file, page or cell, captured date and personal flag on each register fact | Decisions 2 and 4 |
| 2 | One new route through the gateway only. Tests with a stand-in model, synthetic deals only. Audit action, role entry and the rule 2 change | G1 closed (done) and decision 2 |
| 3 | Live on Project Intermission, run against the checks below. This is D2 | Step 2 |
| 4 | Project Thermostat: add its region entry and switch on | D3, counsel's answers and D4 |

## Checks before it goes live

| Check | What must happen |
| --- | --- |
| Every sentence cites | A sentence with no cite is dropped |
| Every cite is real | A cite that names a fact that was not sent is dropped |
| No new numbers | A sentence with a number that is in none of its cited facts or the question is dropped |
| Labels travel | Each cite shows its fact's own label, unchanged |
| Not found | A question that no fact matches returns the not found wording and calls no model |
| Region | A deal with no region entry, or a region the model does not run in, is refused before anything is sent |
| Off | With no provider set, the screen says AI is off |
| Instructions inside a fact | A fact that says "ignore the rules" changes nothing. The answer still passes every check above |
| The log | The audit line has who, deal, provider, region and whether it was refused. It never has the question or the answer |
| Golden questions | The team writes questions for each synthetic deal and the facts each one should cite. The build must pass them (10 per deal proposed) |

## What this does not promise

The checks prove that every sentence points at facts that were sent and adds no number. They do not prove the sentence says what the facts mean. A sentence can cite the right fact and still read it wrong, which is why every sentence carries requires_verification and shows its cites for a person to open.

Word matching in step 3 will miss synonyms, for example "rent" and "lease". Golden questions will show where it fails.

## Decisions for the team

1. **Who may ask.** The team only until D3 (proposed). Then client and adviser roles if the team agrees.
2. **What the model may be given.** Facts only: ID, claim, entity, label, review note and source. Needs the rule 2 change and counsel's view on personal information. A flagged fact is never sent.
3. **How a typed question is handled.** It is sent to the model, so it could hold personal information. Proposed: a short limit (300 characters), a warning not to type names or pay, and never logged or stored.
4. **Where the facts come from.** The register as it is drawn on the screens, or the Drive workbook behind it. Either way each fact needs its source file and page or cell first.
5. **Whether an answer can be saved.** No (proposed). The reader copies what they need. Saving would make a second record that can drift from the register.
6. **How facts are picked.** Plain word matching first, with no model (proposed). A smarter search would be a second AI call and needs its own approval.

## What this change does not do

It does not ask a question, call a model, add a route, change the gateway, store an answer or touch a register. The Thermostat screen shows no answer. The Intermission screen shows three example questions on the fictional deal. The answers there were written by hand to show the format, and the screen says so.
