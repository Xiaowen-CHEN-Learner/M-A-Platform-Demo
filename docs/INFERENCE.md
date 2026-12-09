# Model gateway: switching where AI inference runs

Diligence Workspace can write a plain-English summary of the deal repository findings with an AI model. The model, provider and region are settings, so moving inference from the US to Canada means changing settings and redeploying. No code changes. The code is in `backend/app/inference.py`.

The gateway is **off** until `INFERENCE_PROVIDER` is set. Leave it off until gate P1 (policy sign-off) closes and counsel has answered the deal's privacy questions.

## AI compliance comes first

No deal is exempt, synthetic or fictional ones included: the app is built as if every deal held real data. `backend/app/compliance.py` decides, deal by deal, whether AI may run: where the deal's storage and buyer's users sit (declared in `backend/app/compliance.json`), where the AI model and the app run (worked out from `INFERENCE_*` and `APP_REGION`), and, when any place is outside Quebec and the deal holds personal information, whether the privacy impact assessment is acknowledged (name and date; the app keeps no assessment). A deal that is not compliant gets "AI compliance is required for <feature>." and none of its findings are sent. Each service's own published terms apply; Settings links them. Status for every deal: `GET /api/compliance/status`, shown on Settings.

## Settings (Cloud Run environment)

| Setting | Example | Notes |
| --- | --- | --- |
| `INFERENCE_PROVIDER` | `anthropic`, `vertex`, `bedrock` | Unset means off. |
| `INFERENCE_REGION` | `us-east5`, `northamerica-northeast1`, `ca-central-1` | Must be a single region. Global and multi-region endpoints are refused because they have no single jurisdiction. |
| `INFERENCE_MODEL` | the provider's model id | On Bedrock, cross-region profiles (`us.`, `global.`) are refused; use the in-region model id. |
| `INFERENCE_PROJECT` | Google Cloud project id | Vertex only. |
| `INFERENCE_RESIDENCY` | `mydeal=CA-QC` | Optional. Narrows where one deal's findings may be processed, on top of AI compliance. It never widens it. |
| `ANTHROPIC_API_KEY` / `BEDROCK_API_KEY` | (secret) | Stored only in Secret Manager. Vertex uses the Cloud Run service account and needs no key. |

The jurisdiction of each region is in `REGIONS` in `inference.py`: `northamerica-northeast1` (Montréal) and `ca-central-1` are CA-QC, `northamerica-northeast2` is CA-ON. A deal set to `CA` accepts any Canadian region. A deal set to `CA-QC` accepts only Quebec.

## Examples

- **US provider:** `INFERENCE_PROVIDER=anthropic`, `INFERENCE_MODEL=<model id>`. A deal's findings are sent only once its entry in `compliance.json` makes it compliant with the model in the United States.
- **Canada (Quebec) for a deal that must stay there, after counsel agrees:** `INFERENCE_PROVIDER=bedrock` or `vertex`, `INFERENCE_REGION=ca-central-1` or `northamerica-northeast1`, a model available in that region, and `INFERENCE_RESIDENCY=mydeal=CA-QC;...`.

## Models that run in Canada (checked 27 Nov 2026)

The gateway accepts a Canadian region only with a model that the provider documents as processed there (`CANADA_MODELS` and `CANADA_PROFILES` in `inference.py`). Every other model is refused.

| Option | Where processing stays | Models | Fit |
| --- | --- | --- | --- |
| Vertex AI, `northamerica-northeast1` (Montréal) | Quebec | Gemini 3.8 Flash (in-region ML processing since 9 Nov 2026, retires no earlier than 2 Sep 2027), Gemini 3.5 Flash, plus the older Gemini 2.5 family and 2.0 Flash | The best documented Quebec-only option. Gemini 3.8 Flash is the pick. Google's top models (Gemini 4 Argon and Carbon) are US, EU, London or Singapore only. |
| Bedrock, Canada cross-Region profile | Canada (Montréal and Calgary) | Claude Sonnet 5.5 (`ca.anthropic.claude-sonnet-5-5`, since 14 Nov 2026) and Claude Haiku 5.5 (`ca.anthropic.claude-haiku-5-5`, since 22 Oct 2026) | Canadian, but not Quebec-only. It fits a deal set to `CA`, not `CA-QC`. Call from `ca-central-1` or `ca-west-1`. Opus 5.5 and Fable have no Canada profile (`us.` routes to the US). AWS calls these "limited model selection" profiles: newer models may not be added. |
| Bedrock In-Region `ca-central-1` | Quebec | No current Claude model | Not usable for Claude. |
| Claude on Vertex AI | — | No Canadian endpoint | Regional endpoints serve Sonnet 4.6 and earlier, in US and EU regions. |
| Azure OpenAI, Canada East (Québec City) / Central | Quebec or Canada | GPT-5.1 and GPT-5.2 on regional Provisioned (reserved) capacity; no GPT-6.x model in any regional deployment | Not supported by this gateway. Reserved capacity is priced for steady, high volume. |
| OpenAI direct, or OpenAI on Bedrock from Canada | Not Canada | Storage can be in Canada; processing is US, EU or global | Not usable for a Canadian setting. |

So for a deal that must stay in Canada, the choice depends on counsel's answer:
- **Quebec-only (`CA-QC`):** Vertex Montréal with Gemini 3.8 Flash.
- **Canada-wide (`CA`):** Bedrock Canada profile with Claude Sonnet 5.5 (`INFERENCE_REGION=ca-central-1`, `INFERENCE_MODEL=ca.anthropic.claude-sonnet-5-5`).

Re-check before switching. This changes every few weeks.

## What is sent and what is shown

- **Sent:** the computed repository findings only. That means codes, entity ids, counts, labels and the finding text. No documents, names, Drive files or rows are sent.
- **Shown:** only sentences that cite finding ids from the request, and whose numbers all appear in the findings they cite. Everything else is rejected, and the rejection count is shown. Every sentence carries `requires_verification`.

## Turning it on

1. Create the secret, if the provider needs one: `gcloud secrets create anthropic-api-key` (or `bedrock-api-key`) and add a version.
2. Add the settings to `--set-env-vars` in `.github/workflows/deploy.yml`. Add the secret to `--set-secrets`, for example `ANTHROPIC_API_KEY=anthropic-api-key:latest`. Do this in a pull request that a repository owner approves.
3. For Vertex, give the Cloud Run service account the `roles/aiplatform.user` role.
4. Open Deal repository and check the model line in the summary block.
