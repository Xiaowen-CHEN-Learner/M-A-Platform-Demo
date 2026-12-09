# Request tracker: the seller request list and Q&A

Design for the request list (not the review gate G2 on the Documents and Leadership screens). It is for the team to agree. This change adds two static screens and one column of IDs. It sends nothing, stores nothing and calls no model.

Credit: Xavier Chen, Jared Mount, Michael Kiernan, Ben Beauchamp, An Pham.

## What it is for

On disclosure day the seller starts answering. The team needs one place that says what was asked, who is chasing it, when it was sent, what came back, which file answers it, and which gate item it unblocks. Today that lives on six screens with different codes, different status words and no owner or date on any of them.

## What exists today

| List | Where | Entries | Status words |
| --- | --- | --- | --- |
| Questions for the seller, SQ-01 to SQ-11 | Questions to ask | 11 | Open, Partly answered, Held for counsel |
| People, L-01 to L-08 (detail of SQ-11) | Leadership & key people | 8 | Not sent |
| Workforce questions, now W-01 to W-05 | Workforce | 5 | none |
| Seller documents asked for | Documents | 11 | Draft, not sent |
| Contract requests, CR-01 to CR-10 | Legal & regulatory | 10 | none |
| Ledger requests, LR-01 to LR-20 | Templates | 20 | none |
| Questions for the client, CQ-01 to CQ-11 | Questions to ask | 11 | Open, Awaiting information, With the client's counsel |

Several of these ask for the same thing (owner pay, licences, guarantees, work in progress). The Request tracker screen lists six overlaps for the team to settle.

## The structure

A **request** is one question the seller must answer. It has one or more **items**: the documents or data sets asked for under it. An **answer** is what came back for an item.

- Requests keep the code they already have. Nothing is renumbered, because screens point at these codes (SQ-02 appears inside CQ-04). New requests continue each series.
- Items take a letter: SQ-01a, SQ-01b. The "Ask for" text on Questions to ask already lists them, separated by semicolons.
- An item is matched to a file. A request's status follows its items.

## Fields

| Field | What it holds | Filled by |
| --- | --- | --- |
| ID | The existing code | Analyst |
| Request | One question or ask, in plain words, no personal information | Analyst |
| Issue | The QoE issue it answers (Q-01) or the list it comes from | Analyst |
| Items | One line per document or data set | Analyst |
| Goes to | Seller through the client, the client, or counsel first | Analyst |
| Needed for | The gate item it unblocks (G2 or G3) | Deal lead |
| Owner | One buyer-side person who chases it | Deal lead |
| Sent | Date and by whom | Owner |
| Due | The date agreed, or the gate it must beat | Owner |
| Status | One of the eight below | Owner |
| Answer | One line, where the file is, its evidence label. Never the personal details | Analyst |
| Matched files | The file for each item, who approved the match, when | A person |
| Follow-ups | New requests the answer raised | Analyst |

Owner, Sent, Due, Matched files and Follow-ups are new. Needed for exists today only on the Intermission request list (its Gate column). On Gates & approvals the item "Raise the 13 QoE questions and send the document request list" is the gate item the first requests feed.

## Statuses

| Status | Means |
| --- | --- |
| Draft | Written, not sent |
| Held for counsel | The answer will hold personal information. Counsel is asked first |
| Sent | Asked, no reply yet |
| Partly answered | Some items are in |
| Answered | Every item is in. The label stays until an analyst ties it to a return, statement or ledger |
| Closed | Checked, and the model or issue is updated. This closes the gate item |
| Not disclosed | The seller declines or says it does not exist. Any figure that depends on it reads "Not disclosed" |
| Withdrawn | No longer needed, with the reason. Never deleted |

Words in use today map as follows. Open becomes Draft until a sent date is recorded, then Sent. (On Questions to ask, Open means "no answer on file" and does not say whether the question was sent, so the Thermostat screen carries it over as Open.) Awaiting information and Awaiting written confirmation become Sent. With the client's counsel becomes Held for counsel.

## Rules

1. Nothing is deleted.
2. One owner per request.
3. An answer keeps the evidence label it arrived with. Seller figures are `management_provided_unreconciled`. What the seller says about itself is `company_claim`. Only an analyst changes a label, at the gate, as today. The tracker adds no label.
4. No personal information in the tracker. A request whose answer holds names, pay or guarantees is Held for counsel, and the row records the file and page, not the content.
5. A status never changes by itself. A person moves it.

## Tying a file to a request

| Stage | How | State |
| --- | --- | --- |
| Today | A file named the standard way appears on the right screen (`catalog.py`). No request is tied to it | Live |
| 1 | Whoever files a document writes the request codes in its Drive description, for example `requests: SQ-01a, SQ-01b`, next to the `project:` and `screens:` lines the app already reads. The tracker shows the file on those items. A person moves the status. No AI model | Proposed |
| 2 | An AI model suggests which open items a new file answers. Each suggestion names the file and the item. A suggestion that names neither is dropped, as the gateway already does for output that cites nothing. A person approves or rejects every suggestion. The audit log records who | Off |

Stage 2 does not fit the gateway as it is. Rule 2 in `inference.py` says only computed findings go out and never documents, names or Drive files. A request's text and a file's title are not findings. Stage 2 therefore needs a decision by the team and counsel to allow a narrow task (request text and file title only, no file contents), and it stays off until gate P1 closes and counsel answers the privacy questions. Maker is not checker: the model suggests, a person approves.

## Who sees it

The Request tracker screen is team-only (`access.SCREENS`, same as Questions to ask), because it holds the team's working notes. A status-only view for the client and advisers is a decision for the team. Everyone is read-only until gate P1 closes.

When a live tracker is built, each new route needs an action name in `audit.ROUTES` and an entry in `main.API_SCREEN`, and the audit log records who viewed, sent, moved a status or approved a match. It never records request text, answers or file contents.

## Where the rows would live

Proposed: one Drive workbook per deal, for example `MNA_Data_Project<Deal>Requests_draft_v01_<initials>`, with a Requests tab, an Items tab and an Answers tab. The workbook's Drive description carries `screens: Requests`, so the app ties it to the screen the way it ties the other workpapers. Seller documents and answers stay on the Drive and never go into GitHub. Editing stays in Drive until gate P1 closes. After that, writing from the app would go only through `Platform_Uploads`, with no edit, move or delete endpoint.

## Build order

| Step | What | Depends on |
| --- | --- | --- |
| 0 (this change) | Two static screens (Thermostat, Intermission), W-01 to W-05 IDs, this design | Team agrees the structure |
| 1 | Fold in the other lists, settle the overlaps, set owners and a default response time | Decisions 2 and 6 |
| 2 | Drive workbook per deal, read by the app, files tied by description | Decisions 3 and 4 |
| 3 | Writes from the app | Gate P1 closed |
| 4 | AI match suggestions | Decision 5, privacy sign-off, counsel |

## Decisions for the team

1. **Who sees it.** Team only (proposed), or a status-only view for the client.
2. **Owners and response time.** Who assigns owners, and the default response time to ask the seller for. This change invents neither.
3. **Where rows live.** A Drive workbook per deal read by the app (proposed), or written by the app after gate P1.
4. **How a file is tied to a request.** A `requests:` line in the Drive description (proposed).
5. **Whether a model may suggest the match.** Needs a gateway rule change and counsel.
6. **Which overlaps to merge.** One request per ask, the others link to it (proposed).

## What this change does not do

It does not send a request, record an owner or date, change a status, move a file, call a model or add an endpoint. Every Thermostat row shows the status it already has, and "Not set" where no list records the field. The Intermission screen is fictional, shows every request as Draft like Documents and Gates & approvals do, and walks one request through its life with relative days and no figures.
